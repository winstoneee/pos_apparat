import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import datetime
import os
import json
import random

# Для роботи з PDF
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A7
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors

ADMIN_SECRET_KEY = "SUPERADMIN2025"


class ProductsManagerWindow(tk.Toplevel):
    def __init__(self, parent_root, main_app):
        super().__init__(parent_root)
        self.parent = main_app
        self.transient(parent_root)
        self.title("Керування товарами");
        self.geometry("500x500");
        self.configure(bg="#f0f0f0")
        tk.Label(self, text="Список товарів", font=("Calibri", 14, "bold"), bg="#f0f0f0").pack(pady=10)
        list_frame = tk.Frame(self);
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.products_listbox = tk.Listbox(list_frame, font=("Calibri", 12))
        self.products_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.products_listbox.yview)
        self.products_listbox.config(yscrollcommand=scrollbar.set);
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.populate_listbox()
        add_frame = ttk.LabelFrame(self, text="Додати/Редагувати товар")
        add_frame.pack(fill=tk.X, padx=10, pady=10)
        tk.Label(add_frame, text="Назва:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.name_entry = ttk.Entry(add_frame, width=30);
        self.name_entry.grid(row=0, column=1, padx=5, pady=5)
        tk.Label(add_frame, text="Ціна:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.price_entry = ttk.Entry(add_frame);
        self.price_entry.grid(row=1, column=1, padx=5, pady=5, sticky="ew")
        tk.Label(add_frame, text="Кількість:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.quantity_entry = ttk.Entry(add_frame);
        self.quantity_entry.grid(row=2, column=1, padx=5, pady=5, sticky="ew")
        ttk.Button(add_frame, text="Додати/Оновити", command=self.add_product).grid(row=0, column=2, rowspan=3, padx=10,
                                                                                    pady=5, sticky="ns")
        button_frame = tk.Frame(self, bg="#f0f0f0");
        button_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        ttk.Button(button_frame, text="Видалити вибране", command=self.delete_product).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="Зберегти та закрити", command=self.save_and_close).pack(side=tk.RIGHT, padx=5)
        self.products_listbox.bind("<<ListboxSelect>>", self.on_product_select)
        self.protocol("WM_DELETE_WINDOW", self.on_close);
        self.grab_set()

    def populate_listbox(self):
        self.products_listbox.delete(0, tk.END)
        for name, data in sorted(self.parent.products.items()):
            self.products_listbox.insert(tk.END, f"{name} - {data['price']:.2f} грн (залишок: {data['quantity']})")

    def on_product_select(self, event=None):
        selected_index = self.products_listbox.curselection()
        if not selected_index: return
        full_string = self.products_listbox.get(selected_index);
        product_name = full_string.split(' - ')[0]
        data = self.parent.products.get(product_name)
        if data:
            self.name_entry.delete(0, tk.END);
            self.name_entry.insert(0, product_name)
            self.price_entry.delete(0, tk.END);
            self.price_entry.insert(0, str(data['price']))
            self.quantity_entry.delete(0, tk.END);
            self.quantity_entry.insert(0, str(data['quantity']))

    def add_product(self):
        name = self.name_entry.get().strip();
        price_str = self.price_entry.get().strip();
        quantity_str = self.quantity_entry.get().strip()
        if not name or not price_str or not quantity_str: messagebox.showerror("Помилка",
                                                                               "Усі поля мають бути заповнені.",
                                                                               parent=self); return
        try:
            price = float(price_str.replace(',', '.')); quantity = int(quantity_str)
        except ValueError:
            messagebox.showerror("Помилка", "Ціна та кількість мають бути числами.", parent=self); return
        self.parent.products[name] = {"price": price, "quantity": quantity};
        self.populate_listbox()
        self.name_entry.delete(0, tk.END);
        self.price_entry.delete(0, tk.END);
        self.quantity_entry.delete(0, tk.END)
        self.name_entry.focus_set()

    def delete_product(self):
        selected_index = self.products_listbox.curselection()
        if not selected_index: messagebox.showwarning("Увага", "Будь ласка, виберіть товар для видалення.",
                                                      parent=self); return
        full_string = self.products_listbox.get(selected_index);
        product_name = full_string.split(' - ')[0]
        if messagebox.askyesno("Підтвердження", f"Ви впевнені, що хочете видалити '{product_name}'?", parent=self):
            if product_name in self.parent.products: del self.parent.products[product_name]; self.populate_listbox()

    def save_and_close(self):
        self.parent.save_products(); self.parent.refresh_products_display(); self.destroy()

    def on_close(self):
        if messagebox.askyesno("Увага", "Закрити вікно? Незбережені зміни буде втрачено.",
                               parent=self): self.parent.load_products(); self.destroy()


class CardPaymentWindow(tk.Toplevel):
    def __init__(self, parent_root, amount):
        super().__init__(parent_root)
        self.amount = amount;
        self.payment_successful = False
        self.transient(parent_root);
        self.title("Оплата картою");
        self.geometry("350x250");
        self.resizable(False, False)
        tk.Label(self, text=f"Сума до сплати: {self.amount:.2f} грн", font=("Calibri", 14, "bold")).pack(pady=10)
        main_frame = ttk.Frame(self, padding="10");
        main_frame.pack(fill=tk.BOTH, expand=True)
        tk.Label(main_frame, text="Номер карти:").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Entry(main_frame).grid(row=0, column=1, sticky="ew")
        tk.Label(main_frame, text="Термін дії (MM/YY):").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Entry(main_frame).grid(row=1, column=1, sticky="ew")
        tk.Label(main_frame, text="CVV:").grid(row=2, column=0, sticky="w", pady=2)
        ttk.Entry(main_frame, show="*").grid(row=2, column=1, sticky="ew")
        main_frame.columnconfigure(1, weight=1)
        button_frame = tk.Frame(self);
        button_frame.pack(pady=10)
        ttk.Button(button_frame, text="Оплатити", command=self.process_payment).pack(side=tk.LEFT, padx=10)
        ttk.Button(button_frame, text="Скасувати", command=self.destroy).pack(side=tk.LEFT, padx=10)
        self.protocol("WM_DELETE_WINDOW", self.destroy);
        self.grab_set();
        self.wait_window(self)

    def process_payment(self): messagebox.showinfo("Успіх", "Оплату успішно проведено!",
                                                   parent=self); self.payment_successful = True; self.destroy()


class POS_System_App:
    def __init__(self, root):
        self.root = root
        self.total_cash_in_register = 0.0;
        self.current_receipt = {};
        self.log_file_path = None
        self.current_day = None;
        self.products = {};
        self.products_file = "products.json"
        self.cashiers = {};
        self.cashiers_file = "cashiers.json";
        self.current_cashier = None
        self.daily_stats = {}

        self.container = ttk.Frame(root)
        self.container.pack(fill="both", expand=True)

        self.load_cashiers()
        self.show_role_selection_screen()

    def clear_container(self):
        for widget in self.container.winfo_children():
            widget.destroy()

    def show_role_selection_screen(self):
        self.clear_container()
        self.root.title("Вибір ролі")
        self.root.geometry("400x200")

        self.root.update_idletasks()
        width = self.root.winfo_width();
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2);
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f'{width}x{height}+{x}+{y}')

        role_frame = ttk.Frame(self.container, padding="20")
        role_frame.pack(expand=True)

        ttk.Label(role_frame, text="Увійти як:", font=("Calibri", 18, "bold")).pack(pady=(0, 20))

        style = ttk.Style()
        style.configure("Role.TButton", font=("Calibri", 14), padding=15)

        ttk.Button(role_frame, text="Адміністратор", style="Role.TButton",
                   command=lambda: self.show_login_screen("admin")).pack(fill="x", pady=5)
        ttk.Button(role_frame, text="Касир", style="Role.TButton",
                   command=lambda: self.show_login_screen("касир")).pack(fill="x", pady=5)

    def show_login_screen(self, role):
        self.clear_container()
        title_text = "Вхід для адміністратора" if role == "admin" else "Вхід для касира"
        self.root.title(title_text)
        self.root.geometry("400x200")

        login_frame = ttk.Frame(self.container, padding="20")
        login_frame.pack(expand=True)
        self.username_var = tk.StringVar();
        self.password_var = tk.StringVar()
        ttk.Label(login_frame, text=title_text, font=("Calibri", 18, "bold")).grid(row=0, column=0, columnspan=2,
                                                                                   pady=(0, 10))
        ttk.Label(login_frame, text="Логін:").grid(row=1, column=0, sticky="w", pady=5, padx=5)
        ttk.Entry(login_frame, textvariable=self.username_var, width=30, font=("Calibri", 11)).grid(row=1, column=1,
                                                                                                    sticky="ew", pady=5,
                                                                                                    padx=5)
        ttk.Label(login_frame, text="Пароль:").grid(row=2, column=0, sticky="w", pady=5, padx=5)
        ttk.Entry(login_frame, textvariable=self.password_var, show="*", width=30, font=("Calibri", 11)).grid(row=2,
                                                                                                              column=1,
                                                                                                              sticky="ew",
                                                                                                              pady=5,
                                                                                                              padx=5)
        ttk.Button(login_frame, text="Увійти", command=lambda: self.login(role)).grid(row=3, column=0, columnspan=2,
                                                                                      pady=10)

    def login(self, expected_role):
        user = self.username_var.get();
        pwd = self.password_var.get()
        user_data = self.authenticate(user, pwd)

        if user_data:
            actual_role = user_data["role"]

            if expected_role == "admin" and actual_role != "admin":
                messagebox.showerror("Помилка доступу", "У вас недостатньо прав для входу як адміністратор.")
                return

            self.current_cashier = user
            self.current_user_role = actual_role

            if expected_role == "admin":
                self.show_admin_panel()
            else:  # expected_role is 'касир'
                self.setup_cashier_ui()
        else:
            messagebox.showerror("Помилка", "Неправильний логін або пароль.")

    def show_admin_panel(self):
        self.clear_container();
        self.root.title("Панель Адміністратора");
        self.root.geometry("700x500")
        admin_frame = ttk.Frame(self.container, padding="10");
        admin_frame.pack(fill="both", expand=True)
        users_frame = ttk.LabelFrame(admin_frame, text="Зареєстровані користувачі", padding=10)
        users_frame.pack(side="left", fill="both", expand=True, padx=(0, 10))
        self.users_listbox = tk.Listbox(users_frame, font=("Calibri", 11));
        self.users_listbox.pack(fill="both", expand=True)
        self.populate_users_list()
        ttk.Button(users_frame, text="Видалити вибраного", command=self.remove_user).pack(pady=10)
        reg_frame = ttk.LabelFrame(admin_frame, text="Додати / Редагувати користувача", padding=10)
        reg_frame.pack(side="left", fill="y", padx=(10, 0))
        ttk.Label(reg_frame, text="Логін:").grid(row=0, column=0, sticky="w", pady=5);
        self.reg_username = tk.StringVar()
        ttk.Entry(reg_frame, textvariable=self.reg_username).grid(row=0, column=1, pady=5)
        ttk.Label(reg_frame, text="Пароль:").grid(row=1, column=0, sticky="w", pady=5);
        self.reg_password = tk.StringVar()
        ttk.Entry(reg_frame, textvariable=self.reg_password).grid(row=1, column=1, pady=5)
        ttk.Label(reg_frame, text="Роль:").grid(row=2, column=0, sticky="w", pady=5);
        self.reg_role = tk.StringVar()
        role_combo = ttk.Combobox(reg_frame, textvariable=self.reg_role, values=["касир", "адміністратор"],
                                  state="readonly")
        role_combo.grid(row=2, column=1, pady=5);
        role_combo.set("касир")
        role_combo.bind("<<ComboboxSelected>>", self.toggle_secret_key_field)
        self.secret_key_label = ttk.Label(reg_frame, text="Секретний ключ:")
        self.reg_secret_key = tk.StringVar();
        self.secret_key_entry = ttk.Entry(reg_frame, textvariable=self.reg_secret_key, show="*")
        ttk.Button(reg_frame, text="Додати / Оновити", command=self.add_user).grid(row=5, column=0, columnspan=2,
                                                                                   pady=10)
        self.toggle_secret_key_field()
        nav_frame = ttk.Frame(admin_frame);
        nav_frame.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(nav_frame, text="Перейти до каси", command=self.setup_cashier_ui).pack(side="left", expand=True,
                                                                                          padx=5)
        ttk.Button(nav_frame, text="Вийти", command=self.show_role_selection_screen).pack(side="left", expand=True,
                                                                                          padx=5)

    def toggle_secret_key_field(self, event=None):
        if self.reg_role.get() == "адміністратор":
            self.secret_key_label.grid(row=3, column=0, sticky="w", pady=5);
            self.secret_key_entry.grid(row=3, column=1, pady=5)
        else:
            self.secret_key_label.grid_forget();
            self.secret_key_entry.grid_forget()

    def populate_users_list(self):
        self.users_listbox.delete(0, tk.END)
        for username, data in sorted(self.cashiers.items()):
            self.users_listbox.insert(tk.END, f"{username} ({data['role']})")

    def add_user(self):
        username = self.reg_username.get().strip();
        password = self.reg_password.get().strip();
        role = self.reg_role.get()
        if not username or not password: messagebox.showerror("Помилка", "Логін та пароль не можуть бути порожніми.",
                                                              parent=self.root); return
        if role == "адміністратор":
            secret_key = self.reg_secret_key.get()
            if secret_key != ADMIN_SECRET_KEY: messagebox.showerror("Помилка", "Неправильний секретний ключ.",
                                                                    parent=self.root); return
        self.cashiers[username] = {"password": password, "role": role};
        self.save_cashiers();
        self.populate_users_list()
        messagebox.showinfo("Успіх", f"Користувача '{username}' успішно додано/оновлено.", parent=self.root)
        self.reg_username.set("");
        self.reg_password.set("");
        self.reg_secret_key.set("")

    def remove_user(self):
        selected_index = self.users_listbox.curselection()
        if not selected_index: messagebox.showwarning("Увага", "Виберіть користувача.", parent=self.root); return
        full_string = self.users_listbox.get(selected_index);
        username_to_delete = full_string.split(' (')[0]
        if username_to_delete == self.current_cashier: messagebox.showerror("Помилка",
                                                                            "Ви не можете видалити самі себе.",
                                                                            parent=self.root); return
        if messagebox.askyesno("Підтвердження", f"Видалити '{username_to_delete}'?", parent=self.root):
            del self.cashiers[username_to_delete];
            self.save_cashiers();
            self.populate_users_list()

    def setup_cashier_ui(self):
        self.clear_container();
        self.root.title("POS System");
        self.root.geometry("1100x700")
        BG_COLOR = "#fdfdff";
        FRAME_COLOR = "#ffffff";
        RIGHT_PANEL_COLOR = "#e0f2f1"
        ACCENT_COLOR = "#00796b";
        ACCENT_ACTIVE = "#004d40";
        TEXT_COLOR = "#263238"
        FONT_MAIN = ("Calibri", 11);
        FONT_BOLD = ("Calibri", 11, "bold");
        FONT_HEADER = ("Calibri", 18, "bold")
        FONT_TOTAL = ("Calibri", 16, "bold");
        FONT_CASHIER = ("Calibri", 14, "bold")
        style = ttk.Style();
        style.theme_use('clam')
        style.configure("TFrame", background=BG_COLOR);
        style.configure("Right.TFrame", background=RIGHT_PANEL_COLOR)
        style.configure("TLabel", background=BG_COLOR, foreground=TEXT_COLOR, font=FONT_MAIN)
        style.configure("Right.TLabel", background=RIGHT_PANEL_COLOR, foreground=TEXT_COLOR, font=FONT_MAIN)
        style.configure("Header.TLabel", font=FONT_HEADER, foreground=ACCENT_COLOR)
        style.configure("Total.TLabel", font=FONT_TOTAL, background=RIGHT_PANEL_COLOR)
        style.configure("Cashier.TLabel", font=FONT_CASHIER, background=RIGHT_PANEL_COLOR, foreground=ACCENT_COLOR)
        style.configure("TButton", font=FONT_BOLD, foreground="white", background=ACCENT_COLOR, borderwidth=0,
                        focusthickness=0, padding=10)
        style.map("TButton", background=[('active', ACCENT_ACTIVE)])
        style.configure("Treeview.Heading", font=FONT_BOLD)
        style.configure("Treeview", rowheight=25, font=FONT_MAIN, fieldbackground=FRAME_COLOR, background=FRAME_COLOR)
        style.configure("TRadiobutton", background=RIGHT_PANEL_COLOR, font=FONT_MAIN)
        main_frame = ttk.Frame(self.container, padding=10);
        main_frame.pack(fill=tk.BOTH, expand=True)
        self.products_frame = ttk.Frame(main_frame, style="TFrame");
        self.products_frame.place(x=0, y=0, width=300, relheight=1)
        ttk.Label(self.products_frame, text="Товари", style="Header.TLabel").pack(pady=10)
        self.product_buttons_container = tk.Frame(self.products_frame, bg=BG_COLOR);
        self.product_buttons_container.pack(fill=tk.BOTH, expand=True)
        ttk.Button(self.products_frame, text="Керування товарами", command=self.open_products_manager).pack(
            side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        receipt_frame = tk.Frame(main_frame, bg=FRAME_COLOR, bd=1, relief=tk.SOLID);
        receipt_frame.place(x=310, y=0, width=450, relheight=1)
        ttk.Label(receipt_frame, text="Чек", style="Header.TLabel", background=FRAME_COLOR).pack(pady=10)
        cols = ('product', 'quantity', 'price', 'total');
        self.receipt_tree = ttk.Treeview(receipt_frame, columns=cols, show='headings', height=15)
        self.receipt_tree.heading('product', text='Товар');
        self.receipt_tree.heading('quantity', text='К-сть');
        self.receipt_tree.heading('price', text='Ціна');
        self.receipt_tree.heading('total', text='Сума')
        self.receipt_tree.column('product', width=200);
        self.receipt_tree.column('quantity', width=50, anchor=tk.CENTER);
        self.receipt_tree.column('price', width=80, anchor=tk.E);
        self.receipt_tree.column('total', width=100, anchor=tk.E)
        self.receipt_tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5);
        ttk.Button(receipt_frame, text="Очистити чек", command=self.clear_receipt).pack(pady=10)
        cash_frame = ttk.Frame(main_frame, style="Right.TFrame");
        cash_frame.place(x=770, y=0, relwidth=0.29, relheight=1)
        self.cashier_label = ttk.Label(cash_frame, text=f"Касир: {self.current_cashier}", style="Cashier.TLabel");
        self.cashier_label.pack(pady=(10, 0))
        self.date_label = ttk.Label(cash_frame, text="", font=("Calibri", 10, "italic"), style="Right.TLabel");
        self.date_label.pack()
        ttk.Label(cash_frame, text="Розрахунок", style="Header.TLabel", background=RIGHT_PANEL_COLOR).pack(pady=20)
        self.total_due_label = ttk.Label(cash_frame, text="До сплати: 0.00 грн", style="Total.TLabel");
        self.total_due_label.pack(pady=5)
        self.payment_method = tk.StringVar(value="Готівка")
        payment_frame = ttk.Frame(cash_frame, style="Right.TFrame")
        ttk.Radiobutton(payment_frame, text="Готівка", variable=self.payment_method, value="Готівка",
                        command=self.toggle_payment_fields).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(payment_frame, text="Карта", variable=self.payment_method, value="Карта",
                        command=self.toggle_payment_fields).pack(side=tk.LEFT, padx=10)
        payment_frame.pack(pady=10)
        self.cash_fields_frame = ttk.Frame(cash_frame, style="Right.TFrame")
        ttk.Label(self.cash_fields_frame, text="Отримано готівки:", style="Right.TLabel").pack(pady=(5, 5))
        self.cash_received_var = tk.StringVar()
        cash_entry = ttk.Entry(self.cash_fields_frame, textvariable=self.cash_received_var, font=("Calibri", 14),
                               justify=tk.CENTER);
        cash_entry.pack(pady=5)
        self.change_label = ttk.Label(self.cash_fields_frame, text="Решта: 0.00 грн", style="Total.TLabel",
                                      foreground="green");
        self.change_label.pack(pady=10)
        self.cash_fields_frame.pack()
        self.payment_button = ttk.Button(cash_frame, text="Розрахувати решту", command=self.process_payment);
        self.payment_button.pack(pady=5)
        ttk.Separator(cash_frame, orient='horizontal').pack(fill='x', padx=20, pady=20)
        self.total_cash_label = ttk.Label(cash_frame, text="В касі: 0.00 грн", font=("Calibri", 20, "bold"),
                                          background=RIGHT_PANEL_COLOR);
        self.total_cash_label.pack(pady=5)
        stats_frame = ttk.LabelFrame(cash_frame, text="Ваша статистика за зміну", style="Right.TFrame", padding=10);
        stats_frame.pack(fill="x", padx=10, pady=10)
        self.cashier_items_label = ttk.Label(stats_frame, text="Продано товарів: 0 шт.", style="Right.TLabel",
                                             font=FONT_BOLD);
        self.cashier_items_label.pack(anchor="w")
        self.cashier_sales_label = ttk.Label(stats_frame, text="Сума продажів: 0.00 грн", style="Right.TLabel",
                                             font=FONT_BOLD);
        self.cashier_sales_label.pack(anchor="w")
        day_management_frame = ttk.Frame(cash_frame, style="Right.TFrame");
        day_management_frame.pack(side=tk.BOTTOM, fill=tk.X, padx=10, pady=10)
        if self.current_user_role == 'admin': ttk.Button(day_management_frame, text="Панель адміністратора",
                                                         command=self.show_admin_panel).pack(fill=tk.X, pady=5)
        ttk.Button(day_management_frame, text="Вийти (Logout)", command=self.show_role_selection_screen).pack(fill=tk.X,
                                                                                                              pady=5)
        ttk.Button(day_management_frame, text="Закрити зміну", command=self.end_day).pack(fill=tk.X, pady=5)
        self.load_products();
        self.refresh_products_display();
        self.start_new_day(first_start=True)

    def load_cashiers(self):
        try:
            with open(self.cashiers_file, 'r', encoding='utf-8') as f:
                self.cashiers = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.cashiers = {"admin": {"password": "1234", "role": "admin"}};
            self.save_cashiers()

    def save_cashiers(self):
        with open(self.cashiers_file, 'w', encoding='utf-8') as f: json.dump(self.cashiers, f, indent=4)

    def authenticate(self, username, password):
        user_data = self.cashiers.get(username)
        if user_data and user_data.get("password") == password: return user_data
        return None

    def load_products(self):
        try:
            with open(self.products_file, 'r', encoding='utf-8') as f:
                self.products = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            self.products = {"Хліб": {"price": 20.50, "quantity": 100}, "Молоко": {"price": 35.00, "quantity": 50}};
            self.save_products()

    def save_products(self):
        with open(self.products_file, 'w', encoding='utf-8') as f: json.dump(self.products, f, indent=4,
                                                                             ensure_ascii=False)

    def refresh_products_display(self):
        for widget in self.product_buttons_container.winfo_children(): widget.destroy()
        for name, data in sorted(self.products.items()):
            price = data.get("price", 0);
            quantity = data.get("quantity", 0)
            btn_text = f"{name}\n({price:.2f} грн) | Залишок: {quantity}"
            btn = ttk.Button(self.product_buttons_container, text=btn_text,
                             command=lambda n=name, d=data: self.add_to_receipt(n, d))
            if quantity <= 0: btn.config(state=tk.DISABLED)
            btn.pack(fill=tk.X, padx=10, pady=5)

    def add_to_receipt(self, name, data):
        price = data.get("price", 0);
        current_in_receipt = self.current_receipt.get(name, {}).get("quantity", 0)
        if data.get("quantity", 0) <= current_in_receipt: messagebox.showwarning("Недостатньо товару",
                                                                                 f"Товар '{name}' закінчився на складі."); return
        if name in self.current_receipt:
            self.current_receipt[name]["quantity"] += 1
        else:
            self.current_receipt[name] = {"price": price, "quantity": 1}
        self.update_receipt_display()

    def process_payment(self):
        total_due = sum(item['price'] * item['quantity'] for item in self.current_receipt.values())
        if total_due == 0: return
        payment_method = self.payment_method.get();
        change = 0.0;
        cash_received = 0.0
        if payment_method == "Готівка":
            try:
                cash_received = float(self.cash_received_var.get())
            except ValueError:
                messagebox.showerror("Помилка", "Будь ласка, введіть коректну суму готівки."); return
            if cash_received < total_due: messagebox.showwarning("Увага", "Отримано недостатньо готівки!"); return
            change = cash_received - total_due;
            self.change_label.config(text=f"Решта: {change:.2f} грн");
            payment_successful = True
        else:
            card_window = CardPaymentWindow(self.root, total_due);
            payment_successful = card_window.payment_successful
        if payment_successful:
            cashier = self.current_cashier
            if cashier not in self.daily_stats: self.daily_stats[cashier] = {"items_sold": 0, "total_sales": 0.0}
            items_in_sale = sum(d['quantity'] for d in self.current_receipt.values())
            self.daily_stats[cashier]['items_sold'] += items_in_sale
            self.daily_stats[cashier]['total_sales'] += total_due
            self.update_cashier_stats_display()
            for name, data in self.current_receipt.items():
                if name in self.products: self.products[name]["quantity"] -= data["quantity"]
            self.save_products();
            self.refresh_products_display()
            timestamp = datetime.datetime.now()
            receipt_filename = self.generate_pdf_receipt(timestamp, total_due, payment_method, cash_received, change)
            self.log_transaction(total_due, payment_method, cash_received, change, receipt_filename)
            self.total_cash_in_register += total_due
            self.total_cash_label.config(text=f"В касі: {self.total_cash_in_register:.2f} грн")
            self.root.after(2000, self.clear_for_next_customer)

    def update_cashier_stats_display(self):
        cashier = self.current_cashier
        stats = self.daily_stats.get(cashier, {"items_sold": 0, "total_sales": 0.0})
        self.cashier_items_label.config(text=f"Продано товарів: {stats['items_sold']} шт.")
        self.cashier_sales_label.config(text=f"Сума продажів: {stats['total_sales']:.2f} грн")

    def generate_pdf_receipt(self, timestamp, total_due, payment_method, cash_received, change):
        if not os.path.exists("receipts"): os.makedirs("receipts")
        filename = f"receipts/receipt_{timestamp.strftime('%Y%m%d_%H%M%S')}.pdf"
        c = canvas.Canvas(filename, pagesize=A7)
        try:
            pdfmetrics.registerFont(TTFont('Roboto', 'Roboto-Regular.ttf'));
            pdfmetrics.registerFont(TTFont('Roboto-Bold', 'Roboto-Bold.ttf'))
            font_main = 'Roboto';
            font_bold = 'Roboto-Bold'
        except:
            font_main = 'Helvetica'; font_bold = 'Helvetica-Bold'
        width, height = A7
        color_dark_grey = colors.HexColor("#2F3542");
        color_light_grey = colors.HexColor("#CED6E0");
        color_accent = colors.HexColor("#A8D8B9")
        c.setFillColor(color_accent);
        c.rect(0, height - 50, width, 50, stroke=0, fill=1)
        c.setFillColor(colors.black);
        c.setFont(font_bold, 12);
        c.drawCentredString(width / 2, height - 25, "ХКФК")
        c.setFont(font_main, 8);
        c.drawCentredString(width / 2, height - 40, "Дякуємо за покупку!")
        y = height - 70;
        c.setFillColor(color_dark_grey);
        c.setFont(font_main, 7)
        c.drawCentredString(width / 2, y, f"Чек № {timestamp.strftime('%H%M%S')}");
        y -= 12
        c.drawCentredString(width / 2, y, f"Дата: {timestamp.strftime('%Y-%m-%d %H%M%S')}");
        y -= 12
        c.drawCentredString(width / 2, y, f"Касир: {self.current_cashier}");
        y -= 15
        c.setFont(font_bold, 8);
        c.drawString(15, y, "Товар");
        c.drawRightString(width - 15, y, "Сума")
        y -= 8;
        c.setStrokeColor(color_light_grey);
        c.line(10, y, width - 10, y);
        y -= 12
        c.setFont(font_main, 8)
        for name, data in self.current_receipt.items():
            display_name = (name[:18] + '..') if len(name) > 20 else name
            price_total_str = f"{data['price'] * data['quantity']:.2f}"
            c.drawString(15, y, f"{data['quantity']} x {display_name}");
            c.drawRightString(width - 15, y, price_total_str);
            y -= 12
        y -= 5;
        c.line(10, y, width - 10, y);
        y -= 20
        c.setFont(font_bold, 14);
        c.setFillColor(color_accent);
        c.drawRightString(width - 15, y, f"ВСЬОГО: {total_due:.2f} грн")
        y -= 20;
        c.setFillColor(color_dark_grey);
        c.setFont(font_main, 8)
        if payment_method == "Готівка":
            c.drawRightString(width - 15, y, f"Отримано: {cash_received:.2f}");
            y -= 12
            c.drawRightString(width - 15, y, f"Решта: {change:.2f}")
        else:
            c.drawRightString(width - 15, y, "ОПЛАЧЕНО КАРТОЮ")
        wishes = ["Гарного дня та чудового настрою!", "Нехай цей день буде сповнений радості!", "Чекаємо на вас знову!",
                  "Вдалого дня та приємних покупок!"]
        y = 30;
        c.setStrokeColor(color_light_grey);
        c.line(10, y, width - 10, y);
        y -= 20
        c.setFont(font_main, 8);
        c.setFillColor(color_light_grey);
        c.drawCentredString(width / 2, y, random.choice(wishes))
        c.save()
        return filename

    def log_transaction(self, total_due, payment_method, cash_received, change, receipt_filename):
        if not self.log_file_path: return
        with open(self.log_file_path, "a", encoding="utf-8") as f:
            f.write(
                f"--- Транзакція: {datetime.datetime.now().strftime('%H:%M:%S')} (Касир: {self.current_cashier}) ---\n")
            for name, data in self.current_receipt.items():
                f.write(
                    f"  - {name}: {data['quantity']} x {data['price']:.2f} = {data['quantity'] * data['price']:.2f}\n")
            f.write(f"Спосіб оплати: {payment_method}\n");
            f.write(f"Сума до сплати: {total_due:.2f}\n")
            if payment_method == "Готівка": f.write(f"Отримано: {cash_received:.2f}\n"); f.write(
                f"Решта: {change:.2f}\n")
            f.write(f"PDF чек: {receipt_filename}\n{'-' * 25}\n\n")

    def open_products_manager(self):
        ProductsManagerWindow(self.root, self)

    def update_receipt_display(self):
        for row in self.receipt_tree.get_children(): self.receipt_tree.delete(row)
        total_due = sum(data["quantity"] * data["price"] for data in self.current_receipt.values())
        for name, data in self.current_receipt.items():
            self.receipt_tree.insert('', tk.END, values=(
            name, data["quantity"], f"{data['price']:.2f}", f"{data['quantity'] * data['price']:.2f}"))
        self.total_due_label.config(text=f"До сплати: {total_due:.2f} грн")

    def clear_receipt(self):
        self.current_receipt = {}; self.update_receipt_display(); self.clear_for_next_customer()

    def clear_for_next_customer(self):
        self.cash_received_var.set("");
        self.change_label.config(text="Решта: 0.00 грн")
        if self.current_receipt: self.current_receipt = {}; self.update_receipt_display()

    def toggle_payment_fields(self):
        if self.payment_method.get() == "Готівка":
            self.cash_fields_frame.pack(); self.payment_button.config(text="Розрахувати решту")
        else:
            self.cash_fields_frame.pack_forget(); self.payment_button.config(text="Оплатити картою")

    def start_new_day(self, first_start=False):
        if not first_start and not messagebox.askyesno("Почати новий день?", "Це обнулить касу. Продовжити?"): return
        if self.log_file_path: self.end_day(silent=True, exit_app=False)
        if first_start: self.daily_stats = {}
        self.current_day = datetime.date.today();
        date_str = self.current_day.strftime("%Y-%m-%d")
        self.date_label.config(text=f"Сьогодні: {date_str}");
        reports_dir = "reports"
        if not os.path.exists(reports_dir): os.makedirs(reports_dir)
        self.log_file_path = os.path.join(reports_dir, f"report_{date_str}.txt")
        self.total_cash_in_register = 0.0;
        self.total_cash_label.config(text=f"В касі: {self.total_cash_in_register:.2f} грн")
        self.clear_receipt()
        self.update_cashier_stats_display()
        with open(self.log_file_path, "a", encoding="utf-8") as f:
            if first_start or not self.daily_stats:
                f.write(
                    f"{'=' * 40}\nЗВІТ ЗА {date_str}\nДень розпочато: {datetime.datetime.now().strftime('%H:%M:%S')}\nКасир на зміні: {self.current_cashier}\n{'=' * 40}\n\n")
        if not first_start: messagebox.showinfo("Новий день", f"Робочий день {date_str} розпочато.")

    def end_day(self, silent=False, exit_app=True):
        if not self.log_file_path:
            if exit_app: self.root.destroy()
            return
        if not silent and not messagebox.askyesno("Закрити день?",
                                                  f"Зберегти фінальний звіт і вийти з програми?"): return
        with open(self.log_file_path, "a", encoding="utf-8") as f:
            f.write(f"\n\n--- СТАТИСТИКА КАСИРІВ ЗА ДЕНЬ ---\n")
            for cashier, stats in self.daily_stats.items():
                f.write(f"  Касир: {cashier}\n")
                f.write(f"    - Продано товарів: {stats['items_sold']} шт.\n")
                f.write(f"    - Загальна сума продажів: {stats['total_sales']:.2f} грн\n")
            f.write(
                f"\n{'=' * 40}\nДень завершено: {datetime.datetime.now().strftime('%H:%M:%S')}\nЗАГАЛЬНА СУМА В КАСІ: {self.total_cash_in_register:.2f} грн\n{'=' * 40}\n")
        if not silent: messagebox.showinfo("День закрито", f"Звіт збережено: {self.log_file_path}")
        if exit_app: self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = POS_System_App(root)
    root.mainloop()