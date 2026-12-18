import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

DB_FILE = "sinhvien.db"
FIELDS = ("ma_sv", "ho_ten", "ngay_sinh", "gioi_tinh", "lop", "nganh", "diem10")
COLUMNS = FIELDS + ("diem_chu", "diem4", "hoc_luc")


def connect_db():
	db = sqlite3.connect(DB_FILE)
	db.row_factory = sqlite3.Row
	db.execute("""CREATE TABLE IF NOT EXISTS sinh_vien (
		ma_sv TEXT PRIMARY KEY, ho_ten TEXT NOT NULL, ngay_sinh TEXT NOT NULL,
		gioi_tinh TEXT NOT NULL, lop TEXT NOT NULL, nganh TEXT NOT NULL,
		diem10 REAL NOT NULL, diem_chu TEXT NOT NULL, diem4 REAL NOT NULL,
		hoc_luc TEXT NOT NULL)""")
	# Bổ sung cột thiếu trong bảng cũ, giữ nguyên dữ liệu hiện có.
	existing = {row[1] for row in db.execute("PRAGMA table_info(sinh_vien)")}
	definitions = {"ma_sv": "TEXT", "ho_ten": "TEXT", "ngay_sinh": "TEXT",
				   "gioi_tinh": "TEXT", "lop": "TEXT", "nganh": "TEXT",
				   "diem10": "REAL", "diem_chu": "TEXT", "diem4": "REAL",
				   "hoc_luc": "TEXT"}
	for name in COLUMNS:
		if name not in existing:
			db.execute(f"ALTER TABLE sinh_vien ADD COLUMN {name} {definitions[name]}")
	db.commit()
	return db


db = connect_db()


def ket_qua(diem):
	bang = [(9, "A+", 4.0), (8.5, "A", 3.7), (8, "B+", 3.5),
			(7, "B", 3.0), (6.5, "C+", 2.5), (5.5, "C", 2.0),
			(5, "D+", 1.5), (4, "D", 1.0), (0, "F", 0.0)]
	chu, diem4 = next((chu, d4) for moc, chu, d4 in bang if diem >= moc)
	if diem4 >= 3.6:
		hoc_luc = "Xuất sắc"
	elif diem4 >= 3.2:
		hoc_luc = "Giỏi"
	elif diem4 >= 2.5:
		hoc_luc = "Khá"
	elif diem4 >= 2:
		hoc_luc = "Trung bình"
	elif diem4 >= 1:
		hoc_luc = "Yếu"
	else:
		hoc_luc = "Kém"
	return chu, diem4, hoc_luc


def clear_form():
	for var in inputs.values():
		var.set("")
	selected_id[0] = None
	tree.selection_remove(tree.selection())
	entries["ma_sv"].focus_set()


def validate_form():
	data = {key: inputs[key].get().strip() for key in FIELDS}
	if any(not value for value in data.values()):
		messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ thông tin sinh viên.")
		return None
	try:
		datetime.strptime(data["ngay_sinh"], "%d/%m/%Y")
	except ValueError:
		messagebox.showwarning("Ngày sinh không hợp lệ", "Ngày sinh cần đúng định dạng DD/MM/YYYY.")
		return None
	if data["gioi_tinh"] not in ("Nam", "Nữ", "Khác"):
		messagebox.showwarning("Giới tính không hợp lệ", "Vui lòng chọn Nam, Nữ hoặc Khác.")
		return None
	try:
		diem = float(data["diem10"].replace(",", "."))
		if not 0 <= diem <= 10:
			raise ValueError
	except ValueError:
		messagebox.showwarning("Điểm không hợp lệ", "Điểm hệ 10 phải là số từ 0 đến 10.")
		return None
	data["diem10"] = diem
	return data


def load_students(keyword=""):
	tree.delete(*tree.get_children())
	search = f"%{keyword.strip()}%"
	rows = db.execute(
		"SELECT * FROM sinh_vien WHERE ma_sv LIKE ? OR ho_ten LIKE ? ORDER BY ma_sv",
		(search, search)).fetchall()
	for row in rows:
		tree.insert("", "end", values=tuple(row[col] for col in COLUMNS))


def add_student():
	data = validate_form()
	if data is None:
		return
	chu, diem4, hoc_luc = ket_qua(data["diem10"])
	try:
		db.execute("INSERT INTO sinh_vien VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
				   tuple(data[c] for c in FIELDS) + (chu, diem4, hoc_luc))
		db.commit()
	except sqlite3.IntegrityError:
		messagebox.showerror("Trùng mã", "Mã sinh viên đã tồn tại.")
		return
	load_students(search_var.get())
	clear_form()


def update_student():
	data = validate_form()
	if data is None:
		return
	old_id = selected_id[0]
	if not old_id:
		messagebox.showinfo("Chưa chọn sinh viên", "Chọn một sinh viên trong bảng để sửa.")
		return
	chu, diem4, hoc_luc = ket_qua(data["diem10"])
	try:
		db.execute("""UPDATE sinh_vien SET ma_sv=?, ho_ten=?, ngay_sinh=?, gioi_tinh=?,
			lop=?, nganh=?, diem10=?, diem_chu=?, diem4=?, hoc_luc=? WHERE ma_sv=?""",
				   tuple(data[c] for c in FIELDS) + (chu, diem4, hoc_luc, old_id))
		db.commit()
	except sqlite3.IntegrityError:
		messagebox.showerror("Trùng mã", "Mã sinh viên đã tồn tại.")
		return
	load_students(search_var.get())
	clear_form()


def delete_student():
	ma_sv = selected_id[0]
	if not ma_sv:
		messagebox.showinfo("Chưa chọn sinh viên", "Chọn một sinh viên trong bảng để xóa.")
		return
	if messagebox.askyesno("Xác nhận xóa", f"Bạn có chắc muốn xóa sinh viên {ma_sv} không?"):
		db.execute("DELETE FROM sinh_vien WHERE ma_sv=?", (ma_sv,))
		db.commit()
		load_students(search_var.get())
		clear_form()


def select_student(_event=None):
	selection = tree.selection()
	if not selection:
		return
	values = tree.item(selection[0], "values")
	selected_id[0] = values[0]
	for key, value in zip(FIELDS, values[:len(FIELDS)]):
		inputs[key].set(value)


def search_students():
	load_students(search_var.get())


def reset_search():
	search_var.set("")
	load_students()


root = tk.Tk()
root.title("Quản lý sinh viên")
root.geometry("1200x700")
root.minsize(900, 560)
root.configure(bg="#f1f5f9")
style = ttk.Style(root)
style.theme_use("clam")
style.configure("TFrame", background="#f1f5f9")
style.configure("Card.TFrame", background="white")
style.configure("TLabel", background="white", foreground="#263449", font=("Arial", 10))
style.configure("Title.TLabel", font=("Arial", 15, "bold"), foreground="#174a7e")
style.configure("Treeview", rowheight=29, font=("Arial", 9))
style.configure("Treeview.Heading", font=("Arial", 9, "bold"))
style.configure("Blue.TButton", background="#1976d2", foreground="white", padding=7)
style.map("Blue.TButton", background=[("active", "#125da5")])

main = ttk.Frame(root, padding=14)
main.pack(fill="both", expand=True)
main.columnconfigure(0, weight=1, minsize=285)
main.columnconfigure(1, weight=2, minsize=500)
main.rowconfigure(0, weight=1)

# Phần nhập liệu cuộn độc lập; các nút luôn nằm bên dưới vùng cuộn.
left = ttk.Frame(main, style="Card.TFrame", padding=13)
left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
left.columnconfigure(0, weight=1)
ttk.Label(left, text="THÔNG TIN SINH VIÊN", style="Title.TLabel").pack(anchor="w", pady=(0, 10))
form_area = ttk.Frame(left, style="Card.TFrame")
form_area.pack(fill="both", expand=True)
form_canvas = tk.Canvas(form_area, bg="white", highlightthickness=0)
form_scroll = ttk.Scrollbar(form_area, orient="vertical", command=form_canvas.yview)
form_canvas.configure(yscrollcommand=form_scroll.set)
form_scroll.pack(side="right", fill="y")
form_canvas.pack(side="left", fill="both", expand=True)
form_inner = ttk.Frame(form_canvas, style="Card.TFrame", padding=(0, 0, 8, 0))
form_window = form_canvas.create_window((0, 0), window=form_inner, anchor="nw")
form_inner.bind("<Configure>", lambda _e: form_canvas.configure(scrollregion=form_canvas.bbox("all")))
form_canvas.bind("<Configure>", lambda e: form_canvas.itemconfigure(form_window, width=e.width))

inputs, entries, selected_id = {}, {}, [None]
labels = [("ma_sv", "Mã sinh viên"), ("ho_ten", "Họ và tên"),
		  ("ngay_sinh", "Ngày sinh (DD/MM/YYYY)"), ("gioi_tinh", "Giới tính"),
		  ("lop", "Lớp"), ("nganh", "Ngành học"), ("diem10", "Điểm số hệ 10")]
for row, (key, label) in enumerate(labels):
	ttk.Label(form_inner, text=label).grid(row=row * 2, column=0, sticky="w", pady=(7, 3))
	var = tk.StringVar()
	inputs[key] = var
	if key == "gioi_tinh":
		widget = ttk.Combobox(form_inner, textvariable=var, values=("Nam", "Nữ", "Khác"),
							  state="readonly", font=("Arial", 10))
	else:
		widget = ttk.Entry(form_inner, textvariable=var, font=("Arial", 10))
	widget.grid(row=row * 2 + 1, column=0, sticky="ew", ipady=5)
	entries[key] = widget
form_inner.columnconfigure(0, weight=1)

buttons = ttk.Frame(left, style="Card.TFrame")
buttons.pack(fill="x", pady=(10, 0))
for text, command in (("Thêm", add_student), ("Sửa", update_student),
					  ("Xóa", delete_student), ("Làm mới", clear_form)):
	ttk.Button(buttons, text=text, command=command, style="Blue.TButton").pack(
		side="left", fill="x", expand=True, padx=2)

right = ttk.Frame(main, style="Card.TFrame", padding=13)
right.grid(row=0, column=1, sticky="nsew")
right.columnconfigure(0, weight=1)
right.rowconfigure(2, weight=1)
ttk.Label(right, text="DANH SÁCH SINH VIÊN", style="Title.TLabel").grid(
	row=0, column=0, sticky="w", pady=(0, 10))
search_bar = ttk.Frame(right, style="Card.TFrame")
search_bar.grid(row=1, column=0, sticky="ew", pady=(0, 10))
search_bar.columnconfigure(0, weight=1)
search_var = tk.StringVar()
search_entry = ttk.Entry(search_bar, textvariable=search_var, font=("Arial", 10))
search_entry.grid(row=0, column=0, sticky="ew", ipady=5, padx=(0, 6))
search_entry.bind("<Return>", lambda _e: search_students())
ttk.Button(search_bar, text="Tìm kiếm", command=search_students, style="Blue.TButton").grid(row=0, column=1, padx=3)
ttk.Button(search_bar, text="Làm mới tìm kiếm", command=reset_search, style="Blue.TButton").grid(row=0, column=2, padx=3)

table_frame = ttk.Frame(right, style="Card.TFrame")
table_frame.grid(row=2, column=0, sticky="nsew")
table_frame.rowconfigure(0, weight=1)
table_frame.columnconfigure(0, weight=1)
headers = ("Mã sinh viên", "Họ và tên", "Ngày sinh", "Giới tính", "Lớp",
		   "Ngành học", "Điểm hệ 10", "Điểm chữ", "Điểm hệ 4", "Xếp loại học lực")
tree = ttk.Treeview(table_frame, columns=COLUMNS, show="headings")
for col, heading in zip(COLUMNS, headers):
	tree.heading(col, text=heading)
	tree.column(col, width=105, minwidth=85, anchor="center", stretch=False)
tree.column("ho_ten", width=145)
tree.column("nganh", width=130)
tree.column("hoc_luc", width=125)
vbar = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
hbar = ttk.Scrollbar(table_frame, orient="horizontal", command=tree.xview)
tree.configure(yscrollcommand=vbar.set, xscrollcommand=hbar.set)
tree.grid(row=0, column=0, sticky="nsew")
vbar.grid(row=0, column=1, sticky="ns")
hbar.grid(row=1, column=0, sticky="ew")
tree.bind("<<TreeviewSelect>>", select_student)

def wheel(event):
	widget = event.widget
	if widget == form_canvas or str(widget).startswith(str(form_canvas)):
		form_canvas.yview_scroll(int(-event.delta / 120), "units")
	elif widget == tree:
		tree.yview_scroll(int(-event.delta / 120), "units")


root.bind_all("<MouseWheel>", wheel)
load_students()
root.mainloop()
db.close()
