"""Local first-run setup for ANPR Smart Gate Alpha 3."""
import tkinter as tk
from tkinter import messagebox
import server


def problem(a, ac, g, gc):
    for role, password, repeat in [('Admin', a, ac), ('Guard', g, gc)]:
        if not password.strip() or not 12 <= len(password) <= 256:
            return role + ' password needs 12–256 characters.'
        if password != repeat:
            return role + ' passwords do not match.'
    if a == g:
        return 'Choose a different password for Guard.'
    return ''


def initialized():
    with server.db.connect() as conn:
        query = conn.exec_driver_sql
        if not query("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").scalar():
            return False
        roles = set(query("SELECT role FROM users").scalars())
        if roles and roles != {"admin", "guard"}:
            raise RuntimeError("Incomplete accounts. Keep the database and check its backup.")
        return bool(roles)


def main():
    if initialized():
        print("Accounts already configured. Starting the dashboard.")
        return 0
    root = tk.Tk()
    root.title('ANPR Smart Gate | Account setup')
    root.configure(bg='white')
    root.option_add('*Font', '{Segoe UI} 11')
    box = tk.Frame(root, bg='white', padx=30, pady=22)
    box.pack(fill='both', expand=True)
    def label(text, size=11, color='#10283e'):
        w = tk.Label(box, text=text, bg='white', fg=color,
                     font=('Segoe UI', size, 'bold'), anchor='w')
        w.pack(fill='x', pady=(6, 2))
        return w

    label('ANPR   /   SMART GATE', 10, '#00786d')
    label('Create local accounts', 19)
    label('Use two different passwords, 12–256 characters each.', 10, '#495e74')
    fields = []
    values = []
    for name in ['Admin password', 'Confirm admin password',
                 'Guard password', 'Confirm guard password']:
        label(name)
        value = tk.StringVar()
        entry = tk.Entry(box, width=42, textvariable=value, show='•',
                         bg='#eff5fa', relief='flat', exportselection=False,
                         highlightthickness=1, highlightbackground='#becfdd',
                         highlightcolor='#00786d')
        entry.pack(fill='x', ipady=6)
        fields.append(entry)
        values.append(value)
    visible = tk.BooleanVar()
    def toggle():
        for entry in fields:
            entry.configure(show='' if visible.get() else '•')
    tk.Checkbutton(box, text='Show passwords', variable=visible, command=toggle,
                   bg='white').pack(anchor='w', pady=(10, 0))
    status = label('', 10)
    def read():
        return [v.get() for v in values]
    def validate(*args):
        error = problem(*read())
        status.configure(text=error or 'Both passwords match their confirmations.',
                         fg='#994318' if error else '#00786d')
        save.configure(state='disabled' if error else 'normal')
    ready = False
    def submit():
        nonlocal ready
        if problem(*read()):
            return
        try:
            server.setup(values[0].get(), values[2].get())
            msg = 'Admin and Guard accounts created. You can now sign in.'
        except ValueError as exc:
            if 'Already initialized' not in str(exc):
                messagebox.showerror('Setup', str(exc))
                return
            msg = 'Accounts already exist. Your original passwords are unchanged.'
        except Exception as exc:
            messagebox.showerror('Setup', 'Unable to save accounts. Check database access.\n' + type(exc).__name__)
            return
        for v in values:
            v.set('')
        ready = True
        messagebox.showinfo('ANPR Smart Gate', msg)
        root.destroy()
    save = tk.Button(box, text='Create accounts', bg='#00786d', fg='white',
                     disabledforeground='#c4dcd9', relief='flat', command=submit)
    save.pack(fill='x', ipady=7, pady=(10, 0))
    for v in values:
        v.trace_add('write', validate)
    validate()
    fields[0].focus_set()
    root.mainloop()
    return 0 if ready else 1


if __name__ == '__main__':
    raise SystemExit(main())
