// Browser and Node share the same simulation policy.
const GatePolicy = (() => {
  const norm = s => (s || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  const fold = s => norm(s).replace(/[OQD]/g,"0").replace(/[IL]/g,"1").replace(/B/g,"8").replace(/S/g,"5").replace(/Z/g,"2");
  function lev(a, b){
    const m=a.length,n=b.length; if(!m) return n; if(!n) return m;
    let prev=Array.from({length:n+1},(_,i)=>i);
    for(let i=1;i<=m;i++){const cur=[i];for(let j=1;j<=n;j++){cur[j]=Math.min(prev[j]+1,cur[j-1]+1,prev[j-1]+(a[i-1]===b[j-1]?0:1))}prev=cur}
    return prev[n];
  }

  function classify(raw, vehicles, temps = [], now = Date.now()) {
    const p = norm(raw);
    if (!/^[a-z0-9 -]+$/i.test(raw) || !/^(?=.*[A-Z])(?=.*[0-9])[A-Z0-9]{5,9}$/.test(p))
      return {type:"invalid"};
    const exact = vehicles.filter(v => norm(v.plate) === p);
    if (exact.some(v => v.status === "blocked")) return {type:"blocked"};
    if (exact.length > 1 || exact.some(v => v.status !== "active")) return {type:"conflict"};
    if (exact.length) return {type:"exact", v:exact[0]};
    const near = vehicles.filter(v => fold(v.plate) === fold(p) || lev(norm(v.plate), p) <= 1);
    if (near.length > 1 || near.some(v => v.status !== "active")) return {type:"conflict"};
    if (near.length) return {type:"fuzzy", v:near[0]};
    const valid = temps.filter(t => norm(t.plate) === p && Number.isFinite(t.expires) && t.expires > now);
    if (valid.length > 1) return {type:"conflict"};
    if (valid.length) return {type:"exact", v:{...valid[0], desig:"Temp pass"}};
    return {type:"none"};
  }

  // Simple, deliberately restricted CSV. Reject unsupported formats atomically.
  function serialize(rows) {
    const lines = rows.map(v => {
      const fields = [v.plate,v.owner,v.desig || "",v.status];
      if (fields.some(x => /[,"\r\n]|^\s*[=+@-]/.test(x)))
        throw Error("Use simple fields without commas, quotes, line breaks or formula prefixes.");
      return fields.join(",");
    });
    return ["plate,owner,designation,status", ...lines].join("\n");
  }
  function parse(text) {
    const [header,...lines] = text.trim().split(/\r?\n/);
    if (header !== "plate,owner,designation,status")
      throw Error("A status column is required. Review old lists before importing.");
    const seen = new Set();
    const rows = lines.map(line => {
      const fields = line.split(",").map(x => x.trim());
      const [plate,owner,desig,status] = fields;
      if (fields.length !== 4 || !["active","blocked"].includes(status) ||
          classify(plate,[]).type === "invalid" || seen.has(norm(plate)))
        throw Error("Invalid or duplicate record. No changes made.");
      seen.add(norm(plate));
      return {plate,owner,desig,status};
    });
    serialize(rows);
    return rows;
  }
  function merge(existing, incoming) {
    const map = new Map();
    for (const v of [...existing,...incoming]) {
      const key = norm(v.plate);
      if (!map.has(key) || v.status === "blocked") map.set(key,v);
      else if (map.get(key).status !== "blocked" && (map.get(key).owner !== v.owner || (map.get(key).desig || "") !== (v.desig || "")))
        throw Error("Duplicate active plate. Review records before importing.");
    }
    return [...map.values()];
  }
  return {norm, classify, serialize, parse, merge};
})();
if (typeof module !== "undefined") module.exports = GatePolicy;
