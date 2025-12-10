import tkinter as tk
from tkinter import simpledialog, messagebox
from datetime import datetime

# 状态颜色配置
STATUS_COLORS = {
    'Pending': '#FFFFFF',
    'In Progress': '#E3F2FD',
    'Blocked': '#FFEBEE',
    'Overdue': '#FFCDD2',
    'Completed': '#E8F5E9',
    'Archived': '#F5F5F5'
}

# 状态流转规则
STATUS_TRANSITIONS = {
    'Pending': ['In Progress', 'Blocked', 'Completed', 'Archived'],
    'In Progress': ['Blocked', 'Completed', 'Pending', 'Archived'],
    'Blocked': ['In Progress', 'Pending', 'Archived'],
    'Overdue': ['In Progress', 'Blocked', 'Completed', 'Archived'],
    'Completed': ['In Progress', 'Archived'],
    'Archived': ['Pending']
}

def populate_listbox(listbox, data):
    listbox.delete(0, tk.END)
    for item in data:
        task_id, description, status, due_date, _, _ = item
        display_text = f"[{status}] {description}"
        if due_date:
            display_text += f" (截止: {due_date})"
        listbox.insert(tk.END, display_text)

def create_button(parent, text, command):
    button = tk.Button(parent, text=text, command=command)
    button.pack(side=tk.LEFT, padx=20)

def get_selected_tab(notebook):
    return notebook.tab(notebook.select(), "text")

def handle_tab_change(selected_tab, buttons_frame):
    if selected_tab == "Completed Tasks":
        hide_buttons(buttons_frame, ["Add Task", "Mark Complete", "Delete Task"])
        show_button(buttons_frame, "Delete Completed Task")
    else:
        show_buttons(buttons_frame, ["Add Task", "Mark Complete", "Delete Task"])
        hide_button(buttons_frame, "Delete Completed Task")

def get_user_input(root, title, prompt, initialvalue=None):
    return simpledialog.askstring(title, prompt, initialvalue=initialvalue)

def get_date_input(root, title, prompt):
    date_str = simpledialog.askstring(title, prompt)
    if date_str:
        try:
            # 尝试解析日期格式 YYYY-MM-DD
            datetime.strptime(date_str, '%Y-%m-%d')
            return date_str
        except ValueError:
            messagebox.showerror("错误", "日期格式不正确，请使用 YYYY-MM-DD 格式")
            return None
    return None

def validate_status_transition(current_status, new_status):
    return new_status in STATUS_TRANSITIONS.get(current_status, [])

def get_display_text(task):
    task_id, description, status, due_date, _, _ = task
    display_text = f"[{status}] {description}"
    if due_date:
        display_text += f" (截止: {due_date})"
    return display_text

def show_status_message(parent, message):
    messagebox.showinfo("状态更新", message)

def add_task_to_listbox(listbox, data_list, new_task):
    data_list.append(new_task)
    listbox.insert(tk.END, new_task)

def get_selected_task(listbox):
    selected_index = listbox.curselection()
    if selected_index:
        return listbox.get(selected_index)

def move_task(source_listbox, source_data, task, dest_listbox, dest_data):
    source_index = source_listbox.curselection()
    if source_index:
        source_listbox.delete(source_index)
        source_data.remove(task)
        dest_data.append(task)
        dest_listbox.insert(tk.END, task)

def delete_task_from_listbox(listbox, data_list, task):
    selected_index = listbox.curselection()
    if selected_index:
        listbox.delete(selected_index)
        del data_list[selected_index[0]]

def hide_button(parent, button_text):
    button = get_button_by_text(parent, button_text)
    if button:
        button.pack_forget()

def show_button(parent, button_text):
    button = get_button_by_text(parent, button_text)
    if button:
        button.pack()

def hide_buttons(parent, button_texts):
    for button_text in button_texts:
        hide_button(parent, button_text)

def show_buttons(parent, button_texts):
    for button_text in button_texts:
        show_button(parent, button_text)

def get_button_by_text(parent, button_text):
    for child in parent.winfo_children():
        if isinstance(child, tk.Button) and child.cget("text") == button_text:
            return child

def create_status_label(parent, status):
    label = tk.Label(parent, text=status, padx=8, pady=4, borderwidth=1, relief="solid")
    label.config(bg=STATUS_COLORS.get(status, '#FFFFFF'))
    return label
