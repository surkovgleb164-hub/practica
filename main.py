# main.py Трекер целей
# Запуск: python main.py


import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import database as db

# Цвета статусов
STATUS_COLORS = {
    "Активно":   "#e8f5e9",
    "Выполнено": "#e3f2fd",
    "Архив":     "#f5f5f5",
}
STATUSES = ["Активно", "Выполнено", "Архив"]
RATINGS  = ["1", "2", "3", "4", "5"]


# Диалог добавления/редактирования цели
def open_record_dialog(parent, conn, record_id=None, on_save=None):
    is_edit = record_id is not None
    dialog = tk.Toplevel(parent)
    dialog.title("Редактировать цель" if is_edit else "Добавить цель")
    dialog.geometry("450x400")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()
    dialog.focus_set()


    # Поля формы
    tk.Label(dialog, text="Название *").grid(row=0, column=0, padx=10, pady=6, sticky=tk.W)
    entry_title = ttk.Entry(dialog, width=35)
    entry_title.grid(row=0, column=1, padx=10, pady=6)


    tk.Label(dialog, text="Описание").grid(row=1, column=0, padx=10, pady=6, sticky=tk.NW)
    text_desc = tk.Text(dialog, width=26, height=4)
    text_desc.grid(row=1, column=1, padx=10, pady=6)


    tk.Label(dialog, text="Категория").grid(row=2, column=0, padx=10, pady=6, sticky=tk.W)
    categories = db.get_all_categories(conn)
    cat_names = [c["name"] for c in categories]
    cat_ids   = [c["id"] for c in categories]
    combo_cat = ttk.Combobox(dialog, values=cat_names, state="readonly", width=32)
    combo_cat.grid(row=2, column=1, padx=10, pady=6)


    tk.Label(dialog, text="Дата (ГГГГ-ММ-ДД)").grid(row=3, column=0, padx=10, pady=6, sticky=tk.W)
    entry_date = ttk.Entry(dialog, width=35)
    entry_date.insert(0, str(date.today()))
    entry_date.grid(row=3, column=1, padx=10, pady=6)


    tk.Label(dialog, text="Рейтинг (1–5)").grid(row=4, column=0, padx=10, pady=6, sticky=tk.W)
    combo_rating = ttk.Combobox(dialog, values=RATINGS, state="readonly", width=32)
    combo_rating.current(2)
    combo_rating.grid(row=4, column=1, padx=10, pady=6)


    tk.Label(dialog, text="Статус").grid(row=5, column=0, padx=10, pady=6, sticky=tk.W)
    status_var = tk.StringVar(value="Активно")
    frame_status = ttk.Frame(dialog)
    frame_status.grid(row=5, column=1, padx=10, pady=6, sticky=tk.W)
    for s in STATUSES:
        ttk.Radiobutton(frame_status, text=s, variable=status_var, value=s).pack(side=tk.LEFT, padx=4)


    if is_edit:
        record = db.get_record_by_id(conn, record_id)
        if record:
            entry_title.insert(0, record["title"])
            text_desc.insert("1.0", record["description"] or "")
            entry_date.delete(0, tk.END)
            entry_date.insert(0, record["date"] or "")
            combo_rating.set(str(record["rating"] or 3))
            status_var.set(record["status"] or "Активно")
            if record["category_name"] in cat_names:
                combo_cat.current(cat_names.index(record["category_name"]))


    # Сохранение
    def save():
        title = entry_title.get().strip()
        if not title:
            messagebox.showwarning("Ошибка", "Поле «Название» обязательно!", parent=dialog)
            return
        desc = text_desc.get("1.0", tk.END).strip()
        cat_index = combo_cat.current()
        cat_id = cat_ids[cat_index] if cat_index >= 0 else None
        rating = int(combo_rating.get())
        status = status_var.get()
        rec_date = entry_date.get().strip() or str(date.today())
        try:
            if is_edit:
                db.update_record(conn, record_id, title, desc, cat_id, rating, status, rec_date)
                messagebox.showinfo("Готово", "Цель обновлена!", parent=dialog)
            else:
                db.add_record(conn, title, desc, cat_id, rating, status, rec_date)
                messagebox.showinfo("Готово", "Цель добавлена!", parent=dialog)
        except Exception as e:
            messagebox.showerror("Ошибка БД", str(e), parent=dialog)
            return
        dialog.destroy()
        if on_save:
            on_save()


    btn_frame = ttk.Frame(dialog)
    btn_frame.grid(row=6, column=0, columnspan=2, pady=10)
    ttk.Button(btn_frame, text="💾 Сохранить", command=save).pack(side=tk.LEFT, padx=8)
    ttk.Button(btn_frame, text="✖ Отмена", command=dialog.destroy).pack(side=tk.LEFT, padx=8)


    dialog.wait_window()


# Диалог категорий
def open_categories_dialog(parent, conn, on_close=None):
    dialog = tk.Toplevel(parent)
    dialog.title("Категории целей")
    dialog.geometry("350x300")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()


    tree = ttk.Treeview(dialog, columns=("name",), show="headings", height=10)
    tree.heading("name", text="Название категории")
    tree.column("name", width=250)
    tree.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)


    def load_categories():
        tree.delete(*tree.get_children())
        for cat in db.get_all_categories(conn):
            tree.insert("", tk.END, iid=str(cat["id"]), values=(cat["name"],))


    load_categories()


    frame_btn = ttk.Frame(dialog)
    frame_btn.pack(pady=5)


    def add_cat():
        win = tk.Toplevel(dialog)
        win.title("Новая категория")
        win.geometry("260x100")
        win.resizable(False, False)
        win.transient(dialog)
        win.grab_set()
        ttk.Label(win, text="Название:").grid(row=0, column=0, padx=8, pady=10)
        entry = ttk.Entry(win, width=20)
        entry.grid(row=0, column=1, padx=8, pady=10)
        def save_cat():
            name = entry.get().strip()
            if not name:
                messagebox.showwarning("Ошибка", "Введите название!", parent=win)
                return
            result = db.add_category(conn, name)
            if result is None:
                messagebox.showwarning("Ошибка", "Такая категория уже есть!", parent=win)
            else:
                win.destroy()
                load_categories()
        ttk.Button(win, text="Добавить", command=save_cat).grid(row=1, column=0, columnspan=2, pady=5)


    def del_cat():
        selected = tree.selection()
        if not selected:
            messagebox.showwarning("Ошибка", "Выберите категорию!", parent=dialog)
            return
        if messagebox.askyesno("Удалить", "Удалить выбранную категорию?", parent=dialog):
            db.delete_category(conn, int(selected[0]))
            load_categories()


    ttk.Button(frame_btn, text="➕ Добавить", command=add_cat).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_btn, text="🗑 Удалить", command=del_cat).pack(side=tk.LEFT, padx=5)
    ttk.Button(frame_btn, text="Закрыть", command=dialog.destroy).pack(side=tk.LEFT, padx=5)


    dialog.wait_window()
    if on_close:
        on_close()


# Диалог статистики
def open_stats_dialog(parent, conn):
    stats = db.get_statistics(conn)
    dialog = tk.Toplevel(parent)
    dialog.title("Статистика целей")
    dialog.geometry("340x380")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()


    tk.Label(dialog, text="📊 Статистика", font=("Arial", 14, "bold")).pack(pady=10)


    info = tk.Text(dialog, width=38, height=18, state=tk.NORMAL, relief=tk.FLAT, bg="#f9f9f9")
    info.pack(padx=15, pady=5)


    lines = [
        f"Всего целей: {stats['total']}",
        f"Средний рейтинг: {stats['avg_rating']} / 5",
        "",
        "── По статусам ──",
    ]
    for s, cnt in stats["by_status"].items():
        lines.append(f"  {s}: {cnt}")
    lines += ["", "── По категориям ──"]
    for cat, cnt in stats["by_category"].items():
        lines.append(f"  {cat}: {cnt}")
    info.insert("1.0", "\n".join(lines))
    info.config(state=tk.DISABLED)
    ttk.Button(dialog, text="Закрыть", command=dialog.destroy).pack(pady=8)


# Главное окно
def main():
    conn = db.init_database()
    root = tk.Tk()
    root.title("🎯 Трекер целей")
    root.geometry("1000x700")
    root.resizable(False, False)
    root.config(bg="#f5f5f5")


    search_var   = tk.StringVar()
    status_var   = tk.StringVar(value="Все")
    category_var = tk.StringVar(value="Все")


    # Функции работы с таблицей
    tree = None
    status_bar_var = tk.StringVar(value="Готово")


    def load_data():
        tree.delete(*tree.get_children())
        records = db.get_all_records(conn,
            search=search_var.get(),
            status_filter=status_var.get(),
            category_filter=category_var.get()
        )
        for rec in records:
            tag = rec["status"] if rec["status"] in STATUS_COLORS else ""
            stars = "★" * (rec["rating"] or 0)
            tree.insert("", tk.END, iid=str(rec["id"]), tags=(tag,),
                        values=(rec["title"], rec["category"] or "—",
                                rec["date"] or "—", stars, rec["status"]))
        status_bar_var.set(f"Целей: {len(records)}")


    def get_selected_id():
        selected = tree.selection()
        return int(selected[0]) if selected else None


    def on_add(): open_record_dialog(root, conn, on_save=load_data)
    def on_edit():
        rid = get_selected_id()
        if rid is None: messagebox.showwarning("Ошибка", "Выберите цель для редактирования!"); return
        open_record_dialog(root, conn, record_id=rid, on_save=load_data)
    def on_delete():
        rid = get_selected_id()
        if rid is None: messagebox.showwarning("Ошибка", "Выберите цель для удаления!"); return
        if messagebox.askyesno("Удалить", "Удалить выбранную цель?"):
            db.delete_record(conn, rid)
            load_data()


    def refresh_category_filter():
        cats = ["Все"] + [c["name"] for c in db.get_all_categories(conn)]
        combo_cat_filter["values"] = cats
        load_data()


    # Гглавное меню
    main_menu = tk.Menu(root)
    file_menu = tk.Menu(main_menu, tearoff=0)
    file_menu.add_command(label="Выход", command=root.quit)
    main_menu.add_cascade(label="Файл", menu=file_menu)


    data_menu = tk.Menu(main_menu, tearoff=0)
    data_menu.add_command(label="➕ Добавить", command=on_add)
    data_menu.add_command(label="✏ Редактировать", command=on_edit)
    data_menu.add_command(label="🗑 Удалить", command=on_delete)
    main_menu.add_cascade(label="Цели", menu=data_menu)


    view_menu = tk.Menu(main_menu, tearoff=0)
    view_menu.add_command(label="📊 Статистика", command=lambda: open_stats_dialog(root, conn))
    view_menu.add_command(label="📁 Категории", command=lambda: open_categories_dialog(root, conn, on_close=refresh_category_filter))
    main_menu.add_cascade(label="Вид", menu=view_menu)


    root.config(menu=main_menu)


    # Панель инструментов
    toolbar = ttk.Frame(root, relief=tk.RAISED)
    toolbar.pack(side=tk.TOP, fill=tk.X, padx=2, pady=2)
    ttk.Button(toolbar, text="➕ Добавить", command=on_add).pack(side=tk.LEFT, padx=4, pady=3)
    ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=2)
    ttk.Button(toolbar, text="✏ Редактировать", command=on_edit).pack(side=tk.LEFT, padx=4, pady=3)
    ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=2)
    ttk.Button(toolbar, text="🗑 Удалить", command=on_delete).pack(side=tk.LEFT, padx=4, pady=3)
    ttk.Separator(toolbar, orient=tk.VERTICAL).pack(side=tk.LEFT, fill=tk.Y, padx=2)
    ttk.Button(toolbar, text="📊 Статистика", command=lambda: open_stats_dialog(root, conn)).pack(side=tk.LEFT, padx=4, pady=3)


    # Панель поиска и фильтров
    search_frame = ttk.Frame(root)
    search_frame.pack(side=tk.TOP, fill=tk.X, padx=8, pady=4)
    ttk.Label(search_frame, text="🔍 Поиск:").pack(side=tk.LEFT)
    ttk.Entry(search_frame, textvariable=search_var, width=20).pack(side=tk.LEFT, padx=4)
    ttk.Button(search_frame, text="Искать", command=load_data).pack(side=tk.LEFT, padx=2)
    ttk.Label(search_frame, text="Статус:").pack(side=tk.LEFT)
    combo_status = ttk.Combobox(search_frame, textvariable=status_var,
                                values=["Все"] + STATUSES, state="readonly", width=12)
    combo_status.pack(side=tk.LEFT, padx=4)
    combo_status.bind("<<ComboboxSelected>>", lambda e: load_data())
    ttk.Label(search_frame, text="Категория:").pack(side=tk.LEFT, padx=(8,0))
    cats = ["Все"] + [c["name"] for c in db.get_all_categories(conn)]
    combo_cat_filter = ttk.Combobox(search_frame, textvariable=category_var,
                                    values=cats, state="readonly", width=14)
    combo_cat_filter.pack(side=tk.LEFT, padx=4)
    combo_cat_filter.bind("<<ComboboxSelected>>", lambda e: load_data())


    # Таблица
    main_frame = ttk.Frame(root)
    main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
    columns = ("title","category","date","rating","status")
    tree = ttk.Treeview(main_frame, columns=columns, show="headings", height=22)
    tree.heading("title", text="Название")
    tree.heading("category", text="Категория")
    tree.heading("date", text="Дата")
    tree.heading("rating", text="Рейтинг")
    tree.heading("status", text="Статус")
    tree.column("title", width=340, anchor=tk.W)
    tree.column("category", width=130, anchor=tk.W)
    tree.column("date", width=100, anchor=tk.CENTER)
    tree.column("rating", width=100, anchor=tk.CENTER)
    tree.column("status", width=110, anchor=tk.CENTER)
    for status, color in STATUS_COLORS.items():
        tree.tag_configure(status, background=color)
    scrollbar = tk.Scrollbar(main_frame, orient=tk.VERTICAL, command=tree.yview)
    tree.config(yscrollcommand=scrollbar.set)
    tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    tree.bind("<Double-1>", lambda e: on_edit())


    context_menu = tk.Menu(root, tearoff=0)
    context_menu.add_command(label="✏ Редактировать", command=on_edit)
    context_menu.add_command(label="🗑 Удалить", command=on_delete)
    def show_context_menu(event):
        row = tree.identify_row(event.y)
        if row: tree.selection_set(row); context_menu.post(event.x_root, event.y_root)
    tree.bind("<Button-3>", show_context_menu)


    # Статусная панель
    status_bar = ttk.Frame(root, relief=tk.SUNKEN)
    status_bar.pack(side=tk.BOTTOM, fill=tk.X)
    ttk.Label(status_bar, textvariable=status_bar_var, anchor=tk.W).pack(side=tk.LEFT, padx=6)


    # Первая загрузка данных 
    load_data()


    root.mainloop()
    conn.close()


if __name__ == "__main__":
    main()

