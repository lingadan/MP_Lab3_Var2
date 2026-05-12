import json
import requests
import os
from datetime import datetime
import tkinter as tk
from tkinter import ttk, messagebox

DATA_FILE = "tasks.json"
PRIORITIES = {"Низкий": 1, "Средний": 2, "Высокий": 3}

class Task:
    def __init__(self, task_id, title, priority, deadline=None, completed=False):
        self.id = task_id
        self.title = title
        self.priority = priority
        self.deadline = deadline
        self.completed = completed

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "priority": self.priority,
            "deadline": self.deadline,
            "completed": self.completed
        }

    @classmethod
    def from_dict(cls, data):
        return cls(data["id"], data["title"], data["priority"], data["deadline"], data["completed"])


class TodoApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Менеджер задач")
        self.root.geometry("900x600")

        self.tasks = []
        self.next_id = 1
        self.load_tasks()

        # Переменные для фильтрации
        self.filter_status = tk.StringVar(value="Все")
        self.filter_priority = tk.StringVar(value="Все")
        self.filter_deadline = tk.StringVar(value="")

        self.create_menu()
        self.create_widgets()
        self.refresh_task_list()

    # ---------------------- Сохранение / загрузка ----------------------
    def load_tasks(self):
        if not os.path.exists(DATA_FILE):
            return
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.tasks = [Task.from_dict(item) for item in data]
            if self.tasks:
                self.next_id = max(t.id for t in self.tasks) + 1
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось загрузить задачи:\n{e}")

    def save_tasks(self):
        try:
            data = [t.to_dict() for t in self.tasks]
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось сохранить задачи:\n{e}")

    # ---------------------- GUI ----------------------
    def create_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Файл", menu=file_menu)
        file_menu.add_command(label="Сохранить", command=self.save_tasks)
        file_menu.add_separator()
        file_menu.add_command(label="Выход", command=self.root.quit)

        task_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Задачи", menu=task_menu)
        task_menu.add_command(label="Добавить", command=self.add_task_dialog)
        task_menu.add_command(label="Редактировать", command=self.edit_task_dialog)
        task_menu.add_command(label="Удалить", command=self.delete_task)
        task_menu.add_command(label="Отметить выполненной", command=self.mark_completed)

        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Вид", menu=view_menu)
        view_menu.add_command(label="Обновить", command=self.refresh_task_list)

    def create_widgets(self):
        # Панель фильтрации
        filter_frame = ttk.LabelFrame(self.root, text="Фильтрация", padding=10)
        filter_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(filter_frame, text="Статус:").grid(row=0, column=0, padx=5)
        status_combo = ttk.Combobox(filter_frame, textvariable=self.filter_status,
                                    values=["Все", "Выполненные", "Невыполненные"], state="readonly")
        status_combo.grid(row=0, column=1, padx=5)
        status_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_task_list())

        ttk.Label(filter_frame, text="Приоритет:").grid(row=0, column=2, padx=5)
        priority_combo = ttk.Combobox(filter_frame, textvariable=self.filter_priority,
                                      values=["Все", "Низкий", "Средний", "Высокий"], state="readonly")
        priority_combo.grid(row=0, column=3, padx=5)
        priority_combo.bind("<<ComboboxSelected>>", lambda e: self.refresh_task_list())

        ttk.Label(filter_frame, text="Дедлайн не позднее (ГГГГ-ММ-ДД):").grid(row=0, column=4, padx=5)
        deadline_entry = ttk.Entry(filter_frame, textvariable=self.filter_deadline, width=12)
        deadline_entry.grid(row=0, column=5, padx=5)
        ttk.Button(filter_frame, text="Фильтр", command=self.refresh_task_list).grid(row=0, column=6, padx=5)
        ttk.Button(filter_frame, text="Сбросить", command=self.reset_filters).grid(row=0, column=7, padx=5)

        # Таблица задач
        columns = ("ID", "Задача", "Приоритет", "Дедлайн", "Статус")
        self.tree = ttk.Treeview(self.root, columns=columns, show="headings", selectmode="browse")
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100 if col == "ID" else 150)
        self.tree.column("Задача", width=300)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.tree.bind("<Double-1>", lambda e: self.edit_task_dialog())

        # Кнопки действий
        button_frame = ttk.Frame(self.root)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(button_frame, text="Добавить", command=self.add_task_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Редактировать", command=self.edit_task_dialog).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Удалить", command=self.delete_task).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Выполнено", command=self.mark_completed).pack(side=tk.LEFT, padx=5)

    # ---------------------- Фильтрация ----------------------
    def reset_filters(self):
        self.filter_status.set("Все")
        self.filter_priority.set("Все")
        self.filter_deadline.set("")
        self.refresh_task_list()

    def filter_tasks(self):
        result = self.tasks[:]

        status = self.filter_status.get()
        if status == "Выполненные":
            result = [t for t in result if t.completed]
        elif status == "Невыполненные":
            result = [t for t in result if not t.completed]

        priority = self.filter_priority.get()
        if priority in PRIORITIES:
            result = [t for t in result if t.priority == priority]

        deadline_limit = self.filter_deadline.get().strip()
        if deadline_limit:
            try:
                limit_date = datetime.strptime(deadline_limit, "%Y-%m-%d").date()
                result = [t for t in result if t.deadline and
                          datetime.strptime(t.deadline, "%Y-%m-%d").date() <= limit_date]
            except ValueError:
                messagebox.showwarning("Неверный формат", "Дедлайн должен быть в формате ГГГГ-ММ-ДД")
        return result

    def refresh_task_list(self):
        for row in self.tree.get_children():
            self.tree.delete(row)
        for task in self.filter_tasks():
            status_text = "✓ Выполнена" if task.completed else "✗ Не выполнена"
            deadline_display = task.deadline if task.deadline else "—"
            self.tree.insert("", tk.END, values=(
                task.id, task.title, task.priority, deadline_display, status_text
            ))

    # ---------------------- Операции с задачами ----------------------
    def get_selected_task_id(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Нет выбора", "Пожалуйста, выберите задачу в списке.")
            return None
        item = self.tree.item(selected[0])
        return int(item["values"][0])

    def add_task_dialog(self):
        """Диалог добавления новой задачи (одно окно)."""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить задачу")
        dialog.geometry("400x300")
        dialog.resizable(False, False)
        dialog.grab_set()

        ttk.Label(dialog, text="Название:").pack(pady=5)
        title_entry = ttk.Entry(dialog, width=40)
        title_entry.pack()

        ttk.Label(dialog, text="Приоритет:").pack(pady=5)
        priority_var = tk.StringVar(value="Средний")
        priority_combo = ttk.Combobox(dialog, textvariable=priority_var,
                                      values=["Низкий", "Средний", "Высокий"], state="readonly")
        priority_combo.pack()

        ttk.Label(dialog, text="Дедлайн (ГГГГ-ММ-ДД, необязательно):").pack(pady=5)
        deadline_entry = ttk.Entry(dialog, width=20)
        deadline_entry.pack()

        def save():
            title = title_entry.get().strip()
            if not title:
                messagebox.showwarning("Ошибка", "Введите название задачи.")
                return
            priority = priority_var.get()
            deadline = deadline_entry.get().strip()
            if deadline:
                try:
                    datetime.strptime(deadline, "%Y-%m-%d")
                except ValueError:
                    messagebox.showwarning("Ошибка", "Неверный формат даты. Используйте ГГГГ-ММ-ДД")
                    return
            else:
                deadline = None

            new_task = Task(self.next_id, title, priority, deadline, False)
            self.tasks.append(new_task)
            self.next_id += 1
            self.save_tasks()
            self.refresh_task_list()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=15)

    def edit_task_dialog(self):
        task_id = self.get_selected_task_id()
        if task_id is None:
            return
        task = next((t for t in self.tasks if t.id == task_id), None)
        if not task:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title("Редактировать задачу")
        dialog.geometry("400x300")
        dialog.grab_set()

        ttk.Label(dialog, text="Название:").pack(pady=5)
        title_entry = ttk.Entry(dialog, width=40)
        title_entry.insert(0, task.title)
        title_entry.pack()

        ttk.Label(dialog, text="Приоритет:").pack(pady=5)
        priority_var = tk.StringVar(value=task.priority)
        priority_combo = ttk.Combobox(dialog, textvariable=priority_var,
                                      values=["Низкий", "Средний", "Высокий"], state="readonly")
        priority_combo.pack()

        ttk.Label(dialog, text="Дедлайн (ГГГГ-ММ-ДД):").pack(pady=5)
        deadline_entry = ttk.Entry(dialog, width=20)
        deadline_entry.insert(0, task.deadline if task.deadline else "")
        deadline_entry.pack()

        def save():
            title = title_entry.get().strip()
            if not title:
                messagebox.showwarning("Ошибка", "Введите название задачи.")
                return
            priority = priority_var.get()
            deadline = deadline_entry.get().strip()
            if deadline:
                try:
                    datetime.strptime(deadline, "%Y-%m-%d")
                except ValueError:
                    messagebox.showwarning("Ошибка", "Неверный формат даты.")
                    return
            else:
                deadline = None
            task.title = title
            task.priority = priority
            task.deadline = deadline
            self.save_tasks()
            self.refresh_task_list()
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save).pack(pady=15)

    def delete_task(self):
        task_id = self.get_selected_task_id()
        if task_id is None:
            return
        if messagebox.askyesno("Удаление", f"Удалить задачу с ID {task_id}?"):
            self.tasks = [t for t in self.tasks if t.id != task_id]
            self.save_tasks()
            self.refresh_task_list()

    def mark_completed(self):
        task_id = self.get_selected_task_id()
        if task_id is None:
            return
        task = next((t for t in self.tasks if t.id == task_id), None)
        if task:
            task.completed = True
            self.save_tasks()
            self.refresh_task_list()
            messagebox.showinfo("Успех", f"Задача '{task.title}' отмечена как выполненная.")


if __name__ == "__main__":
    root = tk.Tk()
    app = TodoApp(root)
    root.mainloop()