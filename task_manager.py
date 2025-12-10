import tkinter as tk
from tkinter import ttk, messagebox
import functions as func
from database import TaskDatabase
from datetime import datetime

class TaskManagerApp:
    def __init__(self, root, db_file):
        self.root = root
        self.root.title("高级任务管理器")
        self.root.geometry("1200x700")
        
        self.db = TaskDatabase(db_file)
        self.current_view = "list"
        self.last_selected_listbox = None  # 记录最后选中的列表框
        
        # 检查逾期任务
        self.db.check_overdue_tasks()
        
        # 创建主视图切换框架
        self.view_frame = tk.Frame(self.root)
        self.view_frame.pack(pady=10, fill=tk.X)
        
        # 视图切换按钮
        func.create_button(self.view_frame, "列表视图", self.switch_to_list_view)
        func.create_button(self.view_frame, "看板视图", self.switch_to_kanban_view)
        func.create_button(self.view_frame, "日历视图", self.switch_to_calendar_view)
        
        # 主内容区域
        self.content_frame = tk.Frame(self.root)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # 功能按钮框架
        self.buttons_frame = tk.Frame(self.root)
        self.buttons_frame.pack(pady=20)
        
        # 创建功能按钮
        func.create_button(self.buttons_frame, "添加任务", self.add_task)
        func.create_button(self.buttons_frame, "设置状态", self.set_task_status)
        func.create_button(self.buttons_frame, "设置截止日期", self.set_due_date)
        func.create_button(self.buttons_frame, "编辑任务", self.edit_task)
        func.create_button(self.buttons_frame, "删除任务", self.delete_task)
        func.create_button(self.buttons_frame, "刷新数据", self.refresh_all_views)
        
        # 默认显示列表视图
        self.switch_to_list_view()
        
        # 定期检查逾期任务
        self.schedule_overdue_check()
        
    def schedule_overdue_check(self):
        """定时检查逾期任务"""
        self.db.check_overdue_tasks()
        self.refresh_all_views()
        self.root.after(60000, self.schedule_overdue_check)  # 每分钟检查一次
        
    def switch_to_list_view(self):
        """切换到列表视图"""
        self.current_view = "list"
        self.clear_content_frame()
        
        # 创建列表视图
        self.list_notebook = ttk.Notebook(self.content_frame)
        self.list_notebook.pack(fill=tk.BOTH, expand=True)
        
        # 所有任务标签页
        self.all_tasks_tab = tk.Frame(self.list_notebook)
        self.list_notebook.add(self.all_tasks_tab, text="所有任务")
        
        self.all_tasks_listbox = tk.Listbox(self.all_tasks_tab, width=120, height=30)
        self.all_tasks_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.all_tasks_listbox.bind("<<ListboxSelect>>", lambda e, lb=self.all_tasks_listbox: self.on_listbox_select(lb))
        
        # 已归档任务标签页
        self.archived_tasks_tab = tk.Frame(self.list_notebook)
        self.list_notebook.add(self.archived_tasks_tab, text="已归档任务")
        
        self.archived_tasks_listbox = tk.Listbox(self.archived_tasks_tab, width=120, height=30)
        self.archived_tasks_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        self.archived_tasks_listbox.bind("<<ListboxSelect>>", lambda e, lb=self.archived_tasks_listbox: self.on_listbox_select(lb))
        
        self.refresh_list_view()
        
    def switch_to_kanban_view(self):
        """切换到看板视图"""
        self.current_view = "kanban"
        self.clear_content_frame()
        
        # 创建看板容器，支持水平滚动
        self.kanban_container = tk.Frame(self.content_frame)
        self.kanban_container.pack(fill=tk.BOTH, expand=True)
        
        self.kanban_canvas = tk.Canvas(self.kanban_container)
        self.kanban_scrollbar = ttk.Scrollbar(self.kanban_container, orient="horizontal", command=self.kanban_canvas.xview)
        self.kanban_scrollable_frame = ttk.Frame(self.kanban_canvas)
        
        self.kanban_scrollable_frame.bind(
            "<Configure>",
            lambda e: self.kanban_canvas.configure(scrollregion=self.kanban_canvas.bbox("all"))
        )
        
        self.kanban_canvas.create_window((0, 0), window=self.kanban_scrollable_frame, anchor="nw")
        self.kanban_canvas.configure(xscrollcommand=self.kanban_scrollbar.set)
        
        self.kanban_canvas.pack(side="top", fill="both", expand=True)
        self.kanban_scrollbar.pack(side="bottom", fill="x")
        
        # 创建各状态列
        self.status_columns = {}
        statuses = ["Pending", "In Progress", "Blocked", "Overdue", "Completed", "Archived"]
        
        for i, status in enumerate(statuses):
            column_frame = tk.Frame(self.kanban_scrollable_frame, padx=10, pady=5)
            column_frame.grid(row=0, column=i, sticky="nsew")
            
            # 列标题
            title_frame = tk.Frame(column_frame)
            title_frame.pack(fill=tk.X, pady=(0, 5))
            
            status_label = func.create_status_label(title_frame, status)
            status_label.pack()
            
            # 任务列表
            task_list = tk.Listbox(column_frame, width=30, height=25)
            task_list.pack(fill=tk.BOTH, expand=True)
            
            # 支持拖拽（使用正确的拖拽事件）
            task_list.bind("<ButtonPress-1>", self.on_kanban_press)
            task_list.bind("<ButtonRelease-1>", self.on_kanban_release)
            # 记录选中的列表框
            task_list.bind("<<ListboxSelect>>", lambda e, lb=task_list: self.on_listbox_select(lb))
            
            self.status_columns[status] = task_list
            
        self.refresh_kanban_view()
        
    def switch_to_calendar_view(self):
        """切换到日历视图"""
        self.current_view = "calendar"
        self.clear_content_frame()
        
        # 创建日历视图
        self.calendar_frame = tk.Frame(self.content_frame)
        self.calendar_frame.pack(fill=tk.BOTH, expand=True)
        
        # 日历组件
        tk.Label(self.calendar_frame, text="日历视图", font=("Arial", 14)).pack(pady=10)
        
        # 月份选择
        self.calendar_controls = tk.Frame(self.calendar_frame)
        self.calendar_controls.pack(fill=tk.X, padx=20, pady=5)
        
        self.prev_month_btn = tk.Button(self.calendar_controls, text="<", command=self.prev_month)
        self.prev_month_btn.pack(side=tk.LEFT)
        
        self.current_month_label = tk.Label(self.calendar_controls, text="", font=("Arial", 12))
        self.current_month_label.pack(side=tk.LEFT, expand=True)
        
        self.next_month_btn = tk.Button(self.calendar_controls, text=">", command=self.next_month)
        self.next_month_btn.pack(side=tk.RIGHT)
        
        # 日历网格
        self.calendar_grid = tk.Frame(self.calendar_frame)
        self.calendar_grid.pack(pady=10)
        
        # 星期标题
        days = ["日", "一", "二", "三", "四", "五", "六"]
        for i, day in enumerate(days):
            tk.Label(self.calendar_grid, text=day, width=10, height=2, bg="#f0f0f0", relief=tk.RIDGE).grid(row=0, column=i)
        
        # 初始化当前日期
        self.current_calendar_date = datetime.now()
        self.render_calendar()
        
        # 任务列表
        self.calendar_listbox = tk.Listbox(self.calendar_frame, width=120, height=15)
        self.calendar_listbox.pack(fill=tk.BOTH, expand=True, padx=5, pady=10)
        self.calendar_listbox.bind("<<ListboxSelect>>", lambda e, lb=self.calendar_listbox: self.on_listbox_select(lb))
        
        self.refresh_calendar_view()
    
    def render_calendar(self):
        """渲染日历网格"""
        # 清空现有日历
        for widget in self.calendar_grid.winfo_children()[7:]:
            widget.destroy()
            
        year = self.current_calendar_date.year
        month = self.current_calendar_date.month
        
        # 更新月份标签
        self.current_month_label.config(text=f"{year}年{month}月")
        
        # 获取当月第一天
        first_day = datetime(year, month, 1)
        # 获取当月最后一天
        if month == 12:
            last_day = datetime(year, month, 31)
        else:
            last_day = datetime(year, month + 1, 1) - datetime(days=1)
            
        # 获取第一天是星期几
        start_weekday = first_day.weekday()  # 0=周一, 6=周日
        start_weekday = (start_weekday + 1) % 7  # 转换为0=周日, 6=周六
        
        # 获取当月天数
        days_in_month = last_day.day
        
        # 创建日历单元格
        day = 1
        for row in range(1, 7):
            for col in range(7):
                if (row == 1 and col < start_weekday) or day > days_in_month:
                    # 空白单元格
                    lbl = tk.Label(self.calendar_grid, text="", width=10, height=3, relief=tk.RIDGE)
                    lbl.grid(row=row, column=col, padx=1, pady=1)
                else:
                    # 日期单元格
                    current_date = datetime(year, month, day)
                    date_str = current_date.strftime("%Y-%m-%d")
                    
                    # 检查当天是否有任务
                    cursor = self.db.connection.cursor()
                    cursor.execute("SELECT COUNT(*) FROM tasks WHERE due_date = ? AND status != 'Archived'", (date_str,))
                    task_count = cursor.fetchone()[0]
                    
                    bg_color = "#ffffff"
                    if current_date.date() == datetime.now().date():
                        bg_color = "#e6f7ff"  # 今日高亮
                    elif task_count > 0:
                        bg_color = "#f6ffed"  # 有任务的日期
                        
                    lbl = tk.Label(self.calendar_grid, text=str(day), width=10, height=3, 
                                  relief=tk.RIDGE, bg=bg_color,
                                  justify=tk.LEFT, anchor=tk.NW)
                    if task_count > 0:
                        lbl.config(text=f"{day}\n({task_count}个任务)")
                    
                    lbl.bind("<Button-1>", lambda e, d=date_str: self.show_tasks_for_date(d))
                    lbl.grid(row=row, column=col, padx=1, pady=1)
                    day += 1
                    
                if day > days_in_month:
                    break
            if day > days_in_month:
                break
    
    def prev_month(self):
        """上一月"""
        if self.current_calendar_date.month == 1:
            self.current_calendar_date = datetime(self.current_calendar_date.year - 1, 12, 1)
        else:
            self.current_calendar_date = datetime(self.current_calendar_date.year, self.current_calendar_date.month - 1, 1)
        self.render_calendar()
    
    def next_month(self):
        """下一月"""
        if self.current_calendar_date.month == 12:
            self.current_calendar_date = datetime(self.current_calendar_date.year + 1, 1, 1)
        else:
            self.current_calendar_date = datetime(self.current_calendar_date.year, self.current_calendar_date.month + 1, 1)
        self.render_calendar()
    
    def show_tasks_for_date(self, date_str):
        """显示指定日期的任务"""
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT * FROM tasks WHERE due_date = ? AND status != 'Archived' ORDER BY status", (date_str,))
        tasks = cursor.fetchall()
        
        self.calendar_listbox.delete(0, tk.END)
        if tasks:
            for task in tasks:
                display_text = func.get_display_text(task)
                self.calendar_listbox.insert(tk.END, display_text)
        else:
            self.calendar_listbox.insert(tk.END, f"{date_str} 没有任务")
        
    def clear_content_frame(self):
        """清空内容区域"""
        for widget in self.content_frame.winfo_children():
            widget.destroy()
            
    def refresh_all_views(self):
        """刷新所有视图"""
        if self.current_view == "list":
            self.refresh_list_view()
        elif self.current_view == "kanban":
            self.refresh_kanban_view()
        elif self.current_view == "calendar":
            self.refresh_calendar_view()
            
    def refresh_list_view(self):
        """刷新列表视图"""
        tasks = self.db.get_all_tasks()
        func.populate_listbox(self.all_tasks_listbox, tasks)
        
        archived_tasks = self.db.get_archived_tasks()
        func.populate_listbox(self.archived_tasks_listbox, archived_tasks)
        
    def refresh_kanban_view(self):
        """刷新看板视图"""
        for status, listbox in self.status_columns.items():
            tasks = self.db.get_tasks_by_status(status)
            func.populate_listbox(listbox, tasks)
            
    def refresh_calendar_view(self):
        """刷新日历视图"""
        self.calendar_listbox.delete(0, tk.END)
        
        # 获取所有非归档任务并按截止日期排序
        tasks = self.db.get_all_tasks()
        
        # 添加到列表，使用统一的显示格式
        for task in tasks:
            display_text = func.get_display_text(task)
            self.calendar_listbox.insert(tk.END, display_text)
            
    def add_task(self):
        """添加新任务"""
        task_description = func.get_user_input(self.root, "添加任务", "输入任务描述:")
        if task_description:
            due_date = func.get_date_input(self.root, "设置截止日期", "输入截止日期 (YYYY-MM-DD) 或留空:")
            self.db.insert_task(task_description, due_date)
            self.refresh_all_views()
            func.show_status_message(self.root, "任务已添加")
            
    def on_listbox_select(self, listbox):
        """记录用户选中的列表框"""
        self.last_selected_listbox = listbox
    
    def get_selected_task_id(self):
        """获取选中任务的ID"""
        def extract_task_id_from_listbox(listbox, selected_index):
            if 0 <= selected_index < listbox.size():
                item_text = listbox.get(selected_index)
                # 从显示文本中提取ID（格式：ID: 1 - ...）
                if item_text.startswith("ID:"):
                    task_id_part = item_text.split("-")[0].strip()
                    task_id = task_id_part.split(":")[1].strip()
                    return int(task_id)
            return None
        
        # 优先从最后选中的列表框获取选择
        if self.last_selected_listbox:
            selected = self.last_selected_listbox.curselection()
            if selected:
                return extract_task_id_from_listbox(self.last_selected_listbox, selected[0])
        
        # 如果没有记录，则尝试查找所有列表框
        if self.current_view == "list":
            selected_tab = self.list_notebook.tab(self.list_notebook.select(), "text")
            if selected_tab == "所有任务":
                listbox = self.all_tasks_listbox
            else:
                listbox = self.archived_tasks_listbox
                
            selected = listbox.curselection()
            if selected:
                return extract_task_id_from_listbox(listbox, selected[0])
                
        elif self.current_view == "kanban":
            for status, listbox in self.status_columns.items():
                selected = listbox.curselection()
                if selected:
                    return extract_task_id_from_listbox(listbox, selected[0])
                    
        elif self.current_view == "calendar":
            selected = self.calendar_listbox.curselection()
            if selected:
                return extract_task_id_from_listbox(self.calendar_listbox, selected[0])
                
        return None
        
    def set_task_status(self):
        """设置任务状态"""
        task_id = self.get_selected_task_id()
        if not task_id:
            messagebox.showwarning("警告", "请先选择一个任务")
            return
            
        # 获取当前任务状态
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT status FROM tasks WHERE id = ?", (task_id,))
        result = cursor.fetchone()
        if not result:
            messagebox.showerror("错误", "未找到该任务")
            return
            
        current_status = result['status']
        
        # 创建状态选择对话框
        status_dialog = tk.Toplevel(self.root)
        status_dialog.title("设置任务状态")
        status_dialog.geometry("300x250")
        status_dialog.transient(self.root)
        status_dialog.grab_set()
        
        tk.Label(status_dialog, text=f"当前状态: {current_status}", pady=10).pack()
        tk.Label(status_dialog, text="选择新状态:", pady=5).pack()
        
        selected_status = tk.StringVar(value=current_status)
        
        # 只显示允许的状态转换
        allowed_statuses = func.STATUS_TRANSITIONS.get(current_status, [])
        
        for status in allowed_statuses:
            rb = tk.Radiobutton(status_dialog, text=status, variable=selected_status, value=status)
            rb.pack(anchor=tk.W, padx=20)
            
        def save_status():
            new_status = selected_status.get()
            if func.validate_status_transition(current_status, new_status):
                self.db.update_task_status(task_id, new_status)
                self.refresh_all_views()
                func.show_status_message(self.root, f"任务状态已更新为: {new_status}")
                status_dialog.destroy()
            else:
                messagebox.showerror("错误", "不允许此状态转换")
                
        tk.Button(status_dialog, text="保存", command=save_status, pady=5).pack(pady=10)
        
    def set_due_date(self):
        """设置任务截止日期"""
        task_id = self.get_selected_task_id()
        if not task_id:
            messagebox.showwarning("警告", "请先选择一个任务")
            return
            
        # 检查当前状态
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT status FROM tasks WHERE id = ?", (task_id,))
        result = cursor.fetchone()
        
        if result['status'] == 'Blocked':
            messagebox.showerror("错误", "Blocked状态的任务不允许设置截止日期")
            return
            
        due_date = func.get_date_input(self.root, "设置截止日期", "输入新的截止日期 (YYYY-MM-DD):")
        if due_date:
            self.db.update_task_due_date(task_id, due_date)
            self.refresh_all_views()
            func.show_status_message(self.root, "截止日期已更新")
            
    def edit_task(self):
        """编辑任务描述"""
        task_id = self.get_selected_task_id()
        if not task_id:
            messagebox.showwarning("警告", "请先选择一个任务")
            return
            
        # 检查当前状态
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT status, description FROM tasks WHERE id = ?", (task_id,))
        result = cursor.fetchone()
        
        if result['status'] == 'Archived':
            messagebox.showerror("错误", "Archived状态的任务不允许编辑")
            return
            
        new_description = func.get_user_input(self.root, "编辑任务", "输入新的任务描述:", initialvalue=result['description'])
        if new_description:
            self.db.update_task_description(task_id, new_description)
            self.refresh_all_views()
            func.show_status_message(self.root, "任务描述已更新")
            
    def delete_task(self):
        """删除任务"""
        task_id = self.get_selected_task_id()
        if not task_id:
            messagebox.showwarning("警告", "请先选择一个任务")
            return
            
        confirm = messagebox.askyesno("确认删除", "确定要删除这个任务吗？")
        if confirm:
            self.db.delete_task(task_id)
            self.refresh_all_views()
            func.show_status_message(self.root, "任务已删除")
            
    def on_kanban_press(self, event):
        """记录拖拽开始的位置和任务"""
        listbox = event.widget
        self.dragged_task = None
        selected = listbox.curselection()
        if selected:
            self.dragged_task = listbox.get(selected[0])
            self.source_listbox = listbox
    
    def on_kanban_release(self, event):
        """处理拖拽释放，仅在跨列拖拽时才更新状态"""
        if not hasattr(self, 'dragged_task') or not self.dragged_task:
            return
            
        target_listbox = event.widget
        if self.source_listbox == target_listbox:
            # 同一列表内点击，不做任何操作
            self.dragged_task = None
            return
            
        # 提取任务ID
        task_id = None
        if self.dragged_task.startswith("ID:"):
            task_id_part = self.dragged_task.split("-")[0].strip()
            task_id = int(task_id_part.split(":")[1].strip())
        
        if not task_id:
            return
            
        # 获取源状态和目标状态
        source_status = None
        target_status = None
        
        for status, listbox in self.status_columns.items():
            if listbox == self.source_listbox:
                source_status = status
            if listbox == target_listbox:
                target_status = status
                
        if not source_status or not target_status or source_status == target_status:
            self.dragged_task = None
            return
            
        # 获取当前任务状态
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT status FROM tasks WHERE id = ?", (task_id,))
        result = cursor.fetchone()
        if not result:
            self.dragged_task = None
            return
            
        current_status = result['status']
        
        # 验证状态转换
        if func.validate_status_transition(current_status, target_status):
            self.db.update_task_status(task_id, target_status)
            self.refresh_kanban_view()
            func.show_status_message(self.root, f"任务状态已更新为: {target_status}")
            
        self.dragged_task = None
            
    def close(self):
        """关闭数据库连接"""
        self.db.close()