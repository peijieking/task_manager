import tkinter as tk
from tkinter import ttk, simpledialog, messagebox
import functions as func
from database import TaskDatabase
from datetime import datetime, timedelta

class TaskManagerApp:
    def __init__(self, root, db_file):
        self.root = root
        self.root.title("Advanced Task Manager")
        self.root.geometry("1200x700")
        self.db = TaskDatabase(db_file)
        
        # Status configuration
        self.status_colors = {
            'Pending': '#FFFFFF',
            'In Progress': '#E6F3FF',
            'Blocked': '#FFF2F2',
            'Overdue': '#FFCCCC',
            'Completed': '#F0FFF4',
            'Archived': '#F5F5F5'
        }
        
        self.status_flow = {
            'Pending': ['In Progress', 'Blocked', 'Archived'],
            'In Progress': ['Pending', 'Blocked', 'Completed', 'Archived'],
            'Blocked': ['Pending', 'In Progress', 'Archived'],
            'Completed': ['In Progress', 'Archived'],
            'Archived': ['Pending']  # Only can be restored to Pending
        }
        
        # Main view switch
        self.view_selector = ttk.Frame(self.root)
        self.view_selector.pack(pady=10, fill=tk.X)
        
        self.list_view_btn = ttk.Button(self.view_selector, text="列表视图", command=self.show_list_view)
        self.list_view_btn.pack(side=tk.LEFT, padx=5)
        
        self.kanban_view_btn = ttk.Button(self.view_selector, text="看板视图", command=self.show_kanban_view)
        self.kanban_view_btn.pack(side=tk.LEFT, padx=5)
        
        self.calendar_view_btn = ttk.Button(self.view_selector, text="日历视图", command=self.show_calendar_view)
        self.calendar_view_btn.pack(side=tk.LEFT, padx=5)
        
        # Create main container for views
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # List View
        self.create_list_view()
        
        # Kanban View
        self.create_kanban_view()
        
        # Calendar View
        self.create_calendar_view()
        
        # Create buttons for task operations
        self.buttons_frame = tk.Frame(self.root)
        self.buttons_frame.pack(pady=20, fill=tk.X)
        
        func.create_button(self.buttons_frame, "Add Task", self.add_task)
        func.create_button(self.buttons_frame, "Set Status", self.set_task_status)
        func.create_button(self.buttons_frame, "Set Due Date", self.set_due_date)
        func.create_button(self.buttons_frame, "Delete Task", self.delete_task)
        func.create_button(self.buttons_frame, "Refresh", self.refresh_all_views)
        
        # Show list view by default
        self.show_list_view()

    def create_list_view(self):
        self.list_view = tk.Frame(self.main_container)
        
        self.task_tree = ttk.Treeview(self.list_view, columns=('ID', 'Description', 'Status', 'Due Date', 'Created'), show='headings')
        self.task_tree.heading('ID', text='ID')
        self.task_tree.heading('Description', text='Description')
        self.task_tree.heading('Status', text='Status')
        self.task_tree.heading('Due Date', text='Due Date')
        self.task_tree.heading('Created', text='Created')
        
        self.task_tree.column('ID', width=50)
        self.task_tree.column('Description', width=300)
        self.task_tree.column('Status', width=100)
        self.task_tree.column('Due Date', width=120)
        self.task_tree.column('Created', width=150)
        
        self.task_tree.pack(fill=tk.BOTH, expand=True)
        
        # Add scrollbar
        self.scrollbar = ttk.Scrollbar(self.list_view, orient="vertical", command=self.task_tree.yview)
        self.scrollbar.pack(side='right', fill='y')
        self.task_tree.configure(yscrollcommand=self.scrollbar.set)

    def create_kanban_view(self):
        self.kanban_view = tk.Frame(self.main_container)
        
        # Create kanban columns for each status
        self.kanban_columns = {}
        statuses = ['Pending', 'In Progress', 'Blocked', 'Overdue', 'Completed']
        
        for i, status in enumerate(statuses):
            frame = tk.Frame(self.kanban_view, bd=1, relief=tk.SUNKEN)
            frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            label = ttk.Label(frame, text=status, background=self.status_colors[status], font=('Helvetica', 10, 'bold'))
            label.pack(fill=tk.X, padx=5, pady=5)
            
            listbox = tk.Listbox(frame, bg=self.status_colors[status], height=30)
            listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # Enable drag and drop
            listbox.bind('<ButtonPress-1>', self.start_drag)
            listbox.bind('<B1-Motion>', self.on_drag)
            listbox.bind('<ButtonRelease-1>', self.end_drag)
            
            self.kanban_columns[status] = listbox
    
    def create_calendar_view(self):
        self.calendar_view = tk.Frame(self.main_container)
        
        self.calendar_label = ttk.Label(self.calendar_view, text="日历视图 - 按截止日期查看任务", font=('Helvetica', 12, 'bold'))
        self.calendar_label.pack(pady=10)
        
        # Month navigation
        nav_frame = ttk.Frame(self.calendar_view)
        nav_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.prev_month_btn = ttk.Button(nav_frame, text="<", command=self.prev_month)
        self.prev_month_btn.pack(side=tk.LEFT)
        
        self.calendar_month_label = ttk.Label(nav_frame, text="", font=('Helvetica', 11))
        self.calendar_month_label.pack(side=tk.LEFT, expand=True)
        
        self.next_month_btn = ttk.Button(nav_frame, text=">", command=self.next_month)
        self.next_month_btn.pack(side=tk.RIGHT)
        
        # Calendar grid
        self.calendar_frame = tk.Frame(self.calendar_view)
        self.calendar_frame.pack(pady=10, fill=tk.BOTH, expand=True)
        
        self.current_calendar_month = datetime.now().replace(day=1)
        self.draw_calendar()
        
        # Task list below calendar
        self.calendar_tree = ttk.Treeview(self.calendar_view, columns=('Due Date', 'Description', 'Status'), show='headings')
        self.calendar_tree.heading('Due Date', text='截止日期')
        self.calendar_tree.heading('Description', text='任务描述')
        self.calendar_tree.heading('Status', text='状态')
        
        self.calendar_tree.column('Due Date', width=150)
        self.calendar_tree.column('Description', width=500)
        self.calendar_tree.column('Status', width=100)
        
        self.calendar_tree.pack(fill=tk.BOTH, expand=True, pady=10)
    
    def show_list_view(self):
        self.hide_all_views()
        self.list_view.pack(fill=tk.BOTH, expand=True)
        self.refresh_list_view()
    
    def show_kanban_view(self):
        self.hide_all_views()
        self.kanban_view.pack(fill=tk.BOTH, expand=True)
        self.refresh_kanban_view()
    
    def show_calendar_view(self):
        self.hide_all_views()
        self.calendar_view.pack(fill=tk.BOTH, expand=True)
        self.refresh_calendar_view()
    
    def hide_all_views(self):
        for view in [self.list_view, self.kanban_view, self.calendar_view]:
            view.pack_forget()
    
    def refresh_list_view(self):
        # Clear existing data
        for item in self.task_tree.get_children():
            self.task_tree.delete(item)
        
        tasks = self.db.get_all_tasks()
        # Filter out completed and archived tasks
        tasks = [task for task in tasks if task[2] not in ['Completed', 'Archived']]
        for task in tasks:
            task_id, description, status, due_date, created_at, updated_at = task
            
            # Check if task is overdue
            # Correct status handling for overdue tasks
            original_status = status
            if due_date:
                try:
                    due_date_obj = datetime.strptime(due_date, '%Y-%m-%d')
                    if datetime.now() > due_date_obj and original_status not in ['Completed', 'Archived', 'Blocked']:
                        status = 'Overdue'
                except:
                    pass
            
            created_at_str = created_at.split('.')[0] if created_at else ''
            self.task_tree.insert('', tk.END, values=(task_id, description, status, due_date or '', created_at_str))
    
    def refresh_kanban_view(self):
        # Clear all columns
        for status, listbox in self.kanban_columns.items():
            listbox.delete(0, tk.END)
        
        tasks = self.db.get_all_tasks()
        for task in tasks:
            task_id, description, status, due_date, created_at, updated_at = task
            
            # Check if task is overdue
            if status == 'In Progress' and due_date:
                try:
                    due_date_obj = datetime.strptime(due_date, '%Y-%m-%d')
                    if datetime.now() > due_date_obj:
                        status = 'Overdue'
                except:
                    pass
            
            task_display = f"[{task_id}] {description}"
            if due_date:
                task_display += f" (截止: {due_date})"
            
            if status in self.kanban_columns:
                self.kanban_columns[status].insert(tk.END, task_display)
    
    def refresh_calendar_view(self):
        # Clear existing data
        for item in self.calendar_tree.get_children():
            self.calendar_tree.delete(item)
        
        tasks = self.db.get_all_tasks()
        # Sort tasks by due date
        sorted_tasks = sorted(tasks, key=lambda x: x[3] if x[3] else '9999-12-31')
        
        for task in sorted_tasks:
            task_id, description, status, due_date, created_at, updated_at = task
            
            # Check if task is overdue
            if status == 'In Progress' and due_date:
                try:
                    due_date_obj = datetime.strptime(due_date, '%Y-%m-%d')
                    if datetime.now() > due_date_obj:
                        status = 'Overdue'
                except:
                    pass
            
            self.calendar_tree.insert('', tk.END, values=(due_date or '无截止日期', description, status))
    
    def refresh_all_views(self):
        if self.list_view.winfo_ismapped():
            self.refresh_list_view()
        elif self.kanban_view.winfo_ismapped():
            self.refresh_kanban_view()
        elif self.calendar_view.winfo_ismapped():
            self.refresh_calendar_view()
            # Refresh calendar display
            if hasattr(self, 'draw_calendar'):
                self.draw_calendar()

    def add_task(self):
        new_task = simpledialog.askstring("Add Task", "Enter new task description:", parent=self.root)
        if new_task:
            set_due = messagebox.askyesno("Set Due Date", "Would you like to set a due date for this task?")
            due_date = None
            if set_due:
                due_date = simpledialog.askstring("Due Date", "Enter due date (YYYY-MM-DD):", parent=self.root)
                if due_date:
                    try:
                        datetime.strptime(due_date, '%Y-%m-%d')
                    except ValueError:
                        messagebox.showerror("Invalid Date", "Please enter date in YYYY-MM-DD format")
                        due_date = None
            
            task_id = self.db.insert_task(new_task, due_date)
            # Ensure we refresh regardless of direct task_id return handling
            self.refresh_all_views()

    def set_task_status(self):
        # Get selected task from current view
        selected_task_id = None
        
        if self.list_view.winfo_ismapped():
            selected = self.task_tree.selection()
            if selected:
                item = self.task_tree.item(selected[0])
                selected_task_id = item['values'][0]
        elif self.kanban_view.winfo_ismapped():
            for status, listbox in self.kanban_columns.items():
                selected = listbox.curselection()
                if selected:
                    task_text = listbox.get(selected[0])
                    try:
                        # Extract task ID correctly from format: [1] Task description
                        selected_task_id = task_text.split(']')[0][1:]
                        # Convert to integer
                        selected_task_id = int(selected_task_id)
                    except:
                        selected_task_id = None
                    break
        elif self.calendar_view.winfo_ismapped():
            selected = self.calendar_tree.selection()
            if selected:
                item = self.calendar_tree.item(selected[0])
                description = item['values'][1]
                tasks = self.db.get_all_tasks()
                matching_tasks = [task for task in tasks if task[1] == description]
                if matching_tasks:
                    selected_task_id = matching_tasks[0][0]
        
        if not selected_task_id:
            messagebox.showwarning("Warning", "Please select a task first")
            return
        
        task = self.db.get_task_by_id(selected_task_id)
        if not task:
            messagebox.showerror("Error", "Task not found")
            return
        
        current_status = task[2]
        
        # Show status options based on current status
        available_statuses = self.status_flow.get(current_status, [])
        if not available_statuses:
            messagebox.showinfo("Info", "No status transitions available for this task")
            return
        
        # Create status selection dialog
        status_dialog = tk.Toplevel(self.root)
        status_dialog.title("Set Task Status")
        status_dialog.geometry("300x200")
        
        ttk.Label(status_dialog, text=f"Current Status: {current_status}").pack(pady=10)
        ttk.Label(status_dialog, text="New Status:").pack(pady=5)
        
        selected_status = tk.StringVar()
        status_combobox = ttk.Combobox(status_dialog, textvariable=selected_status, values=available_statuses)
        status_combobox.pack(pady=5)
        status_combobox.current(0)
        
        def save_status():
            new_status = selected_status.get()
            
            # Validation rules
            if new_status == 'Blocked' and task[3]:
                if messagebox.askyesno("Blocked Task", "Blocked tasks cannot have due dates. Remove due date?"):
                    self.db.update_task_due_date(selected_task_id, None)
            
            self.db.update_task_status(selected_task_id, new_status)
            status_dialog.destroy()
            self.refresh_all_views()
        
        ttk.Button(status_dialog, text="Save", command=save_status).pack(pady=20)
        status_dialog.transient(self.root)
        status_dialog.grab_set()
    
    def set_due_date(self):
        # Get selected task from current view
        selected_task_id = None
        
        if self.list_view.winfo_ismapped():
            selected = self.task_tree.selection()
            if selected:
                item = self.task_tree.item(selected[0])
                selected_task_id = item['values'][0]
        elif self.kanban_view.winfo_ismapped():
            for status, listbox in self.kanban_columns.items():
                selected = listbox.curselection()
                if selected:
                    task_text = listbox.get(selected[0])
                    selected_task_id = task_text.split(']')[0][1:]
                    break
        elif self.calendar_view.winfo_ismapped():
            selected = self.calendar_tree.selection()
            if selected:
                item = self.calendar_tree.item(selected[0])
                description = item['values'][1]
                tasks = self.db.get_all_tasks()
                matching_tasks = [task for task in tasks if task[1] == description]
                if matching_tasks:
                    selected_task_id = matching_tasks[0][0]
        
        if not selected_task_id:
            messagebox.showwarning("Warning", "Please select a task first")
            return
        
        task = self.db.get_task_by_id(selected_task_id)
        if not task:
            messagebox.showerror("Error", "Task not found")
            return
        
        # Blocked tasks cannot have due dates
        if task[2] == 'Blocked':
            messagebox.showerror("Error", "Blocked tasks cannot have due dates")
            return
        
        current_due_date = task[3] or ""
        due_date = simpledialog.askstring("Set Due Date", f"Enter due date (YYYY-MM-DD)\nCurrent: {current_due_date}", parent=self.root)
        
        if due_date:
            try:
                datetime.strptime(due_date, '%Y-%m-%d')
                self.db.update_task_due_date(selected_task_id, due_date)
                self.refresh_all_views()
            except ValueError:
                messagebox.showerror("Invalid Date", "Please enter date in YYYY-MM-DD format")

    def delete_task(self):
        # Get selected task from current view
        selected_task_id = None
        
        if self.list_view.winfo_ismapped():
            selected = self.task_tree.selection()
            if selected:
                item = self.task_tree.item(selected[0])
                selected_task_id = item['values'][0]
        elif self.kanban_view.winfo_ismapped():
            for status, listbox in self.kanban_columns.items():
                selected = listbox.curselection()
                if selected:
                    task_text = listbox.get(selected[0])
                    selected_task_id = task_text.split(']')[0][1:]
                    break
        elif self.calendar_view.winfo_ismapped():
            selected = self.calendar_tree.selection()
            if selected:
                item = self.calendar_tree.item(selected[0])
                description = item['values'][1]
                tasks = self.db.get_all_tasks()
                matching_tasks = [task for task in tasks if task[1] == description]
                if matching_tasks:
                    selected_task_id = matching_tasks[0][0]
        
        if not selected_task_id:
            messagebox.showwarning("Warning", "Please select a task first")
            return
        
        if messagebox.askyesno("Confirm Delete", f"Are you sure you want to delete task ID: {selected_task_id}?"):
            self.db.delete_task(selected_task_id)
            self.refresh_all_views()
    
    # Drag and drop functionality
    def start_drag(self, event):
        listbox = event.widget
        try:
            index = listbox.nearest(event.y)
            self.dragged_task = listbox.get(index)
            self.dragged_source = listbox
        except:
            self.dragged_task = None
    
    def on_drag(self, event):
        pass
    
    def prev_month(self):
        # Go to previous month
        if self.current_calendar_month.month == 1:
            self.current_calendar_month = self.current_calendar_month.replace(year=self.current_calendar_month.year - 1, month=12)
        else:
            self.current_calendar_month = self.current_calendar_month.replace(month=self.current_calendar_month.month - 1)
        self.draw_calendar()
    
    def next_month(self):
        # Go to next month
        if self.current_calendar_month.month == 12:
            self.current_calendar_month = self.current_calendar_month.replace(year=self.current_calendar_month.year + 1, month=1)
        else:
            self.current_calendar_month = self.current_calendar_month.replace(month=self.current_calendar_month.month + 1)
        self.draw_calendar()
    
    def draw_calendar(self):
        # Clear existing calendar
        for widget in self.calendar_frame.winfo_children():
            widget.destroy()
        
        # Update month label
        month_text = self.current_calendar_month.strftime('%Y年%m月')
        self.calendar_month_label.config(text=month_text)
        
        # Create day headers
        days = ['日', '一', '二', '三', '四', '五', '六']
        for col, day in enumerate(days):
            ttk.Label(self.calendar_frame, text=day, font=('Helvetica', 10, 'bold')).grid(row=0, column=col, padx=2, pady=2, sticky='nsew')
        
        # Get all tasks
        tasks = self.db.get_all_tasks()
        task_dates = {}
        for task in tasks:
            if task[3]:
                try:
                    task_date = datetime.strptime(task[3], '%Y-%m-%d').date()
                    if task_date not in task_dates:
                        task_dates[task_date] = []
                    task_dates[task_date].append(task)
                except:
                    pass
        
        # Calculate first day of month and number of days
        first_day = self.current_calendar_month.replace(day=1)
        last_day = (first_day.replace(month=first_day.month % 12 + 1, day=1) - timedelta(days=1))
        
        # Create calendar grid
        row = 1
        col = first_day.weekday()  # Monday is 0 in Python, convert to Sunday 0
        if col == 6:
            col = 0
        else:
            col += 1
        
        for day in range(1, last_day.day + 1):
            current_date = first_day.replace(day=day).date()
            frame = ttk.Frame(self.calendar_frame, relief='solid', borderwidth=1)
            
            day_label = ttk.Label(frame, text=str(day), width=3)
            day_label.pack(anchor='nw', padx=2, pady=2)
            
            # Highlight today
            if current_date == datetime.now().date():
                day_label.config(background='#E3F2FD', foreground='#1976D2', font=('Helvetica', 9, 'bold'))
            
            # Add tasks for this day
            if current_date in task_dates:
                for task in task_dates[current_date]:
                    task_frame = ttk.Frame(frame)
                    task_frame.pack(fill=tk.X, padx=2, pady=1)
                    
                    task_color = self.status_colors.get(task[2], '#000000')
                    task_label = ttk.Label(task_frame, text=task[1][:10] + ('...' if len(task[1]) > 10 else ''), 
                                         font=('Helvetica', 7), foreground=task_color, wraplength=60)
                    task_label.pack(anchor='w')
            
            frame.grid(row=row, column=col, sticky='nsew', padx=1, pady=1)
            self.calendar_frame.grid_columnconfigure(col, weight=1)
            
            col += 1
            if col > 6:
                col = 0
                row += 1
        
        # Configure row weights
        for i in range(row + 1):
            self.calendar_frame.grid_rowconfigure(i, weight=1)
    
    def end_drag(self, event):
        if not hasattr(self, 'dragged_task') or not self.dragged_task:
            return
            
        # Find target listbox
        target = self.root.winfo_containing(event.x_root, event.y_root)
        if not isinstance(target, tk.Listbox) or target == self.dragged_source:
            return
            
        # Get source and target status
        source_status = None
        target_status = None
        
        for status, listbox in self.kanban_columns.items():
            if listbox == self.dragged_source:
                source_status = status
            if listbox == target:
                target_status = status
        
        if not source_status or not target_status:
            return
            
        # Extract task ID
        try:
            task_id = self.dragged_task.split(']')[0][1:]
            task = self.db.get_task_by_id(task_id)
            if not task:
                return
            
            current_status = task[2]
            
            # Validate status transition
            if target_status not in self.status_flow.get(current_status, []):
                messagebox.showwarning("Invalid Transition", f"Cannot move task from {current_status} to {target_status}")
                return
                
            # Special validation
            if target_status == 'Blocked' and task[3]:
                if not messagebox.askyesno("Blocked Task", "Blocked tasks cannot have due dates. Remove due date?"):
                    return
                self.db.update_task_due_date(task_id, None)
            
            # Update status
            self.db.update_task_status(task_id, target_status)
            self.refresh_kanban_view()
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to move task: {str(e)}")

    def close(self):
        self.db.close()
