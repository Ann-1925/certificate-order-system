import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import sqlite3
from datetime import datetime
import csv
import hashlib
from datetime import datetime

DB_NAME = "spravki.db"
# Пароль "123" в виде SHA-256
STAFF_PASSWORD_HASH = hashlib.sha256("123".encode()).hexdigest()

# Работа с БД
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fio TEXT NOT NULL,
            group_name TEXT NOT NULL,
            contact TEXT NOT NULL,
            spravka_type TEXT NOT NULL,
            comment TEXT,
            status TEXT DEFAULT 'Новая',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()


def add_request(fio, group_name, contact, spravka_type, comment):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO requests (fio, group_name, contact, spravka_type, comment, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (fio, group_name, contact, spravka_type, comment,
          datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    conn.commit()
    conn.close()


def get_requests(search="", status_filter="Все"):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    query = "SELECT id, fio, group_name, spravka_type, status, created_at FROM requests WHERE 1=1"
    params = []
    if search:
        query += " AND (fio LIKE ? OR group_name LIKE ?)"
        params += [f"%{search}%", f"%{search}%"]
    if status_filter and status_filter != "Все":
        query += " AND status = ?"
        params.append(status_filter)
    query += " ORDER BY id DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    return rows


def get_request_by_id(req_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT fio, contact FROM requests WHERE id = ?", (req_id,))
    row = cur.fetchone()
    conn.close()
    return row


def update_status(req_id, new_status):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("UPDATE requests SET status = ? WHERE id = ?", (new_status, req_id))
    conn.commit()
    conn.close()


def delete_request(req_id):
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("DELETE FROM requests WHERE id = ?", (req_id,))
    conn.commit()
    conn.close()


def get_stats():
    conn = sqlite3.connect(DB_NAME)
    cur = conn.cursor()
    cur.execute("SELECT status, COUNT(*) FROM requests GROUP BY status")
    stats = dict(cur.fetchall())
    cur.execute("SELECT COUNT(*) FROM requests")
    total = cur.fetchone()[0]
    conn.close()
    return total, stats


# Масштаб / DPI
def make_dpi_aware():
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


# Главное окно
make_dpi_aware()

root = tk.Tk()
root.title("Система заказа справок")
root.geometry("1000x700")
root.minsize(900, 600)
root.configure(bg="#f4f6f8")

# На весь экран (zoom)
try:
    root.state("zoomed")
except tk.TclError:
    # Linux/Mac
    root.attributes("-zoomed", True)

root.bind("<Escape>", lambda e: root.state("normal"))

# Единый стиль
style = ttk.Style()
try:
    style.theme_use("clam")
except tk.TclError:
    pass

style.configure("TNotebook", background="#f4f6f8", borderwidth=0)
style.configure("TNotebook.Tab", padding=[18, 8], font=("Segoe UI", 11, "bold"))
style.map("TNotebook.Tab",
          background=[("selected", "#2c3e50"), ("!selected", "#dfe6e9")],
          foreground=[("selected", "white"), ("!selected", "#2c3e50")])

style.configure("Treeview", font=("Segoe UI", 10), rowheight=28)
style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background="#2c3e50", foreground="white")
style.map("Treeview.Heading", background=[("active", "#34495e")])

style.configure("Accent.TButton", font=("Segoe UI", 11, "bold"), padding=8)

# Заголовок
header = tk.Frame(root, bg="#2c3e50")
header.pack(fill="x")
tk.Label(header, text="🎓 СИСТЕМА ЗАКАЗА СПРАВОК",
         font=("Segoe UI", 18, "bold"), bg="#2c3e50", fg="white", pady=12).pack()
tk.Label(header, text="Оформление справок онлайн — быстро и удобно",
         font=("Segoe UI", 10), bg="#2c3e50", fg="#bdc3c7", pady=0).pack(pady=(0, 10))

notebook = ttk.Notebook(root)
notebook.pack(fill="both", expand=True, padx=15, pady=15)

# ВКЛАДКА СТУДЕНТА
student_frame = tk.Frame(notebook, bg="#ffffff")
notebook.add(student_frame, text="🎓 Студент")

form = tk.Frame(student_frame, bg="#ffffff", padx=30, pady=20)
form.pack(fill="both", expand=True)

def add_field(parent, row, label, widget):
    tk.Label(parent, text=label, bg="#ffffff", font=("Segoe UI", 11)).grid(
        row=row, column=0, sticky="w", padx=10, pady=8)
    widget.grid(row=row, column=1, padx=10, pady=8, sticky="ew")

entry_fio = tk.Entry(form, width=45, font=("Segoe UI", 11))
add_field(form, 0, "ФИО:", entry_fio)

entry_group = tk.Entry(form, width=45, font=("Segoe UI", 11))
add_field(form, 1, "Группа:", entry_group)

entry_contact = tk.Entry(form, width=45, font=("Segoe UI", 11))
add_field(form, 2, "Телефон / Email:", entry_contact)

tk.Label(form, text="Тип справки:", bg="#ffffff", font=("Segoe UI", 11)).grid(
    row=3, column=0, sticky="w", padx=10, pady=8)
combo_type = ttk.Combobox(form, width=42, font=("Segoe UI", 11), state="readonly",
                          values=["Об обучении", "Для ЕГЭ", "О размере стипендии",
                                  "О выплате стипендии", "Для военкомата",
                                  "С оценками", "Другое"])
combo_type.current(0)
combo_type.grid(row=3, column=1, padx=10, pady=8, sticky="ew")

tk.Label(form, text="Комментарий:", bg="#ffffff", font=("Segoe UI", 11)).grid(
    row=4, column=0, sticky="nw", padx=10, pady=8)
text_comment = tk.Text(form, width=45, height=5, font=("Segoe UI", 11))
text_comment.grid(row=4, column=1, padx=10, pady=8, sticky="ew")

form.columnconfigure(1, weight=1)

# Кнопки
btn_row = tk.Frame(form, bg="#ffffff")
btn_row.grid(row=5, column=0, columnspan=2, pady=20)

def submit_request():
    fio = entry_fio.get().strip()
    group = entry_group.get().strip()
    contact = entry_contact.get().strip()
    spravka_type = combo_type.get()
    comment = text_comment.get("1.0", "end").strip()

    if not fio or not group or not contact:
        messagebox.showerror("Ошибка", "ФИО, группа и контакт обязательны!")
        return

    # Простая валидация контакта
    if "@" not in contact and not any(c.isdigit() for c in contact):
        messagebox.showerror("Ошибка", "Укажите телефон (цифры) или email (с @).")
        return

    add_request(fio, group, contact, spravka_type, comment)
    messagebox.showinfo("Успех", f"✅ Заявка отправлена!\nТип: {spravka_type}\n\n"
                                "Статус можно отслеживать у сотрудника.")
    reset_form()

def reset_form():
    entry_fio.delete(0, "end")
    entry_group.delete(0, "end")
    entry_contact.delete(0, "end")
    text_comment.delete("1.0", "end")
    combo_type.current(0)
    entry_fio.focus_set()

tk.Button(btn_row, text="📨 Отправить заявку", font=("Segoe UI", 12, "bold"),
          bg="#27ae60", fg="white", activebackground="#219150",
          padx=20, pady=8, relief="flat", cursor="hand2",
          command=submit_request).pack(side="left", padx=5)

tk.Button(btn_row, text="🗑 Очистить", font=("Segoe UI", 11),
          bg="#95a5a6", fg="white", activebackground="#7f8c8d",
          padx=20, pady=8, relief="flat", cursor="hand2",
          command=reset_form).pack(side="left", padx=5)

# ВКЛАДКА СОТРУДНИКА
staff_frame = tk.Frame(notebook, bg="#ffffff")

# Панель фильтров
filter_frame = tk.Frame(staff_frame, bg="#ffffff", pady=10)
filter_frame.pack(fill="x", padx=10)

tk.Label(filter_frame, text="Поиск:", bg="#ffffff", font=("Segoe UI", 10)).pack(side="left", padx=5)
entry_search = tk.Entry(filter_frame, font=("Segoe UI", 10), width=25)
entry_search.pack(side="left", padx=5)

tk.Label(filter_frame, text="Статус:", bg="#ffffff", font=("Segoe UI", 10)).pack(side="left", padx=5)
combo_filter = ttk.Combobox(filter_frame, font=("Segoe UI", 10), state="readonly",
                            values=["Все", "Новая", "В обработке", "Готова", "Отклонена"], width=15)
combo_filter.current(0)
combo_filter.pack(side="left", padx=5)

# Таблица
columns = ("ID", "ФИО", "Группа", "Тип справки", "Статус", "Дата")
tree = ttk.Treeview(staff_frame, columns=columns, show="headings", height=15)

for col in columns:
    tree.heading(col, text=col)
    tree.column(col, width=120, anchor="center")
tree.column("ФИО", width=200, anchor="w")
tree.column("Тип справки", width=160, anchor="w")

tree.tag_configure("Готова", background="#d5f5e3")
tree.tag_configure("Отклонена", background="#fadbd8")
tree.tag_configure("В обработке", background="#fef9e7")

tree.pack(fill="both", expand=True, padx=10, pady=5)


def refresh_table(*args):
    for row in tree.get_children():
        tree.delete(row)
    search = entry_search.get().strip()
    status_filter = combo_filter.get()
    for r in get_requests(search, status_filter):
        tag = r[4] if r[4] in ("Готова", "Отклонена", "В обработке") else ""
        tree.insert("", "end", values=r, tags=(tag,))
    update_stats()

entry_search.bind("<KeyRelease>", refresh_table)
combo_filter.bind("<<ComboboxSelected>>", refresh_table)

# Статистика
stats_label = tk.Label(staff_frame, text="", bg="#ffffff", font=("Segoe UI", 10, "italic"), fg="#7f8c8d")
stats_label.pack(pady=2)

def update_stats():
    total, stats = get_stats()
    parts = [f"Всего: {total}"]
    for s in ["Новая", "В обработке", "Готова", "Отклонена"]:
        if s in stats:
            parts.append(f"{s}: {stats[s]}")
    stats_label.config(text="  |  ".join(parts))

# Кнопки действий
btn_frame = tk.Frame(staff_frame, bg="#ffffff")
btn_frame.pack(pady=10)


def get_selected_id():
    selected = tree.selection()
    if not selected:
        messagebox.showwarning("Внимание", "Выберите заявку из списка!")
        return None
    return tree.item(selected[0])["values"][0]


def set_status(new_status):
    req_id = get_selected_id()
    if req_id is None:
        return
    row = get_request_by_id(req_id)
    if not row:
        messagebox.showerror("Ошибка", "Заявка не найдена.")
        return
    update_status(req_id, new_status)
    refresh_table()
    messagebox.showinfo("Статус изменён",
                        f"Заявка №{req_id}: «{new_status}»\n"
                        f"📧 Уведомление: {row[0]} ({row[1]})")


def remove_selected():
    req_id = get_selected_id()
    if req_id is None:
        return
    if messagebox.askyesno("Удаление", f"Удалить заявку №{req_id}?"):
        delete_request(req_id)
        refresh_table()


def export_csv():
    path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV", "*.csv")],
        initialfile=f"spravki_{datetime.now():%Y%m%d_%H%M}.csv")
    if not path:
        return
    rows = get_requests(entry_search.get().strip(), combo_filter.get())
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(columns)
        writer.writerows(rows)
    messagebox.showinfo("Экспорт", f"Сохранено: {path}")


for st, color in [("В обработке", "#f39c12"), ("Готова", "#27ae60"),
                  ("Отклонена", "#e74c3c")]:
    tk.Button(btn_frame, text=st, font=("Segoe UI", 10, "bold"),
              bg=color, fg="white", padx=12, pady=6, relief="flat", cursor="hand2",
              command=lambda s=st: set_status(s)).pack(side="left", padx=5)

tk.Button(btn_frame, text="🔄 Обновить", font=("Segoe UI", 10),
          bg="#3498db", fg="white", padx=12, pady=6, relief="flat", cursor="hand2",
          command=refresh_table).pack(side="left", padx=5)

tk.Button(btn_frame, text="💾 Экспорт CSV", font=("Segoe UI", 10),
          bg="#8e44ad", fg="white", padx=12, pady=6, relief="flat", cursor="hand2",
          command=export_csv).pack(side="left", padx=5)

tk.Button(btn_frame, text="❌ Удалить", font=("Segoe UI", 10),
          bg="#7f8c8d", fg="white", padx=12, pady=6, relief="flat", cursor="hand2",
          command=remove_selected).pack(side="left", padx=5)


# ВХОД СОТРУДНИКА
def staff_login():
    password = simpledialog.askstring(
        "Требуется пароль",
        "Введите пароль для доступа к панели сотрудника:",
        show="*", parent=root)
    if password is None:
        return
    if hashlib.sha256(password.encode()).hexdigest() == STAFF_PASSWORD_HASH:
        if str(staff_frame) not in notebook.tabs():
            notebook.add(staff_frame, text="👨‍💼 Сотрудник")
        notebook.select(staff_frame)
        refresh_table()
    else:
        messagebox.showerror("Доступ запрещён", "Неверный пароль!")


login_btn = tk.Button(root, text="🔒 Войти как сотрудник",
                      font=("Segoe UI", 10, "bold"),
                      bg="#2c3e50", fg="white", activebackground="#34495e",
                      padx=15, pady=6, relief="flat", cursor="hand2",
                      command=staff_login)
login_btn.pack(pady=(0, 10))


if __name__ == "__main__":
    init_db()
    root.mainloop()