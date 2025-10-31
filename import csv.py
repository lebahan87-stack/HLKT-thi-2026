import csv
import os
import random
import time
import threading
import tkinter as tk
from tkinter import messagebox

# ================== CẤU HÌNH ==================
FILE_DE = "de_101.csv"
FILE_KET_QUA = "bai_lam.csv"
SO_CAU_THI = 10

# ================== ĐỌC ĐỀ ==================
def doc_de_ngau_nhien():
    if not os.path.exists(FILE_DE):
        messagebox.showerror("Lỗi", f"Không tìm thấy file {FILE_DE}!")
        return []

    cau_hoi_list = []
    with open(FILE_DE, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f, delimiter=",")
        for row in reader:
            try:
                cau_hoi_list.append({
                    "cau": row["câu"].strip(),
                    "noi_dung": row["Câu hỏi"].strip(),
                    "a": row["A"].strip(),
                    "b": row["B"].strip(),
                    "c": row["C"].strip(),
                    "d": row["D"].strip(),
                    # hỗ trợ nhiều đáp án: "a,b,c"
                    "dap_an": [x.strip().lower() for x in row["Đáp án"].split(",")]
                })
            except Exception as e:
                print("⚠️ Lỗi đọc dòng:", e)

    random.shuffle(cau_hoi_list)
    return cau_hoi_list[:SO_CAU_THI]

# ================== LƯU KẾT QUẢ ==================
def luu_ket_qua(ten, cau_tra_loi, diem, dung, tong, loai):
    file_moi = not os.path.exists(FILE_KET_QUA)
    with open(FILE_KET_QUA, "a", encoding="utf-8", newline="") as f:
        fieldnames = ["Họ tên", "Số câu đúng", "Tổng câu", "Điểm", "Xếp loại", "Bài làm"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if file_moi:
            writer.writeheader()
        writer.writerow({
            "Họ tên": ten,
            "Số câu đúng": dung,
            "Tổng câu": tong,
            "Điểm": diem,
            "Xếp loại": loai,
            "Bài làm": "|".join([",".join(sorted(ans)) for ans in cau_tra_loi])
        })

# ================== GIAO DIỆN CHÍNH ==================
class ThiApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🎓 Thi trắc nghiệm nhiều đáp án")
        self.root.geometry("720x500")

        self.cau_hoi_list = []
        self.cau_tra_loi = []
        self.current = 0
        self.thoi_gian = 0
        self.running = False

        self.man_hinh_dang_nhap()

    # ---------- MÀN HÌNH ĐĂNG NHẬP ----------
    def man_hinh_dang_nhap(self):
        for w in self.root.winfo_children(): w.destroy()

        tk.Label(self.root, text="THI TRẮC NGHIỆM NHIỀU ĐÁP ÁN", font=("Arial", 18, "bold")).pack(pady=20)
        tk.Label(self.root, text="Họ tên thí sinh:").pack()
        self.entry_ten = tk.Entry(self.root, width=40)
        self.entry_ten.pack(pady=5)

        tk.Label(self.root, text="Thời gian làm bài (phút):").pack()
        self.entry_time = tk.Entry(self.root, width=10)
        self.entry_time.insert(0, "5")
        self.entry_time.pack(pady=5)

        tk.Button(self.root, text="Bắt đầu thi", bg="#4CAF50", fg="white", command=self.bat_dau).pack(pady=20)

    # ---------- BẮT ĐẦU THI ----------
    def bat_dau(self):
        ten = self.entry_ten.get().strip()
        if not ten:
            messagebox.showerror("Thiếu thông tin", "Vui lòng nhập họ tên.")
            return

        try:
            self.thoi_gian = int(self.entry_time.get()) * 60
        except ValueError:
            messagebox.showerror("Lỗi", "Thời gian phải là số nguyên!")
            return

        self.ten = ten
        self.cau_hoi_list = doc_de_ngau_nhien()
        if not self.cau_hoi_list:
            return

        self.cau_tra_loi = [[] for _ in self.cau_hoi_list]
        self.current = 0
        self.running = True
        threading.Thread(target=self.dem_nguoc, daemon=True).start()
        self.hien_cau_hoi()

    # ---------- HIỂN THỊ CÂU HỎI ----------
    def hien_cau_hoi(self):
        for w in self.root.winfo_children(): w.destroy()

        q = self.cau_hoi_list[self.current]
        tk.Label(self.root, text=f"Câu {self.current + 1}: {q['noi_dung']}", font=("Arial", 13),
                 wraplength=680, justify="left").pack(pady=15)

        self.vars = {opt: tk.BooleanVar(value=(opt in self.cau_tra_loi[self.current])) for opt in ["a", "b", "c", "d"]}
        for opt in ["a", "b", "c", "d"]:
            tk.Checkbutton(
                self.root,
                text=f"{opt}. {q[opt]}",
                variable=self.vars[opt],
                font=("Arial", 12)
            ).pack(anchor="w", padx=40)

        frame_btn = tk.Frame(self.root)
        frame_btn.pack(pady=20)

        tk.Button(frame_btn, text="⬅ Câu trước", command=self.cau_truoc).pack(side="left", padx=10)
        tk.Button(frame_btn, text="➡ Câu sau", command=self.cau_sau).pack(side="left", padx=10)
        tk.Button(frame_btn, text="🧾 Nộp bài", bg="#f44336", fg="white", command=self.nop_bai).pack(side="left", padx=10)

        self.lbl_timer = tk.Label(self.root, text="", font=("Arial", 12, "bold"), fg="red")
        self.lbl_timer.place(x=600, y=10)
        self.cap_nhat_timer()

    # ---------- ĐIỀU HƯỚNG ----------
    def luu_cau_hien_tai(self):
        self.cau_tra_loi[self.current] = [opt for opt, var in self.vars.items() if var.get()]

    def cau_sau(self):
        self.luu_cau_hien_tai()
        if self.current < len(self.cau_hoi_list) - 1:
            self.current += 1
            self.hien_cau_hoi()

    def cau_truoc(self):
        self.luu_cau_hien_tai()
        if self.current > 0:
            self.current -= 1
            self.hien_cau_hoi()

    # ---------- ĐẾM NGƯỢC ----------
    def dem_nguoc(self):
        while self.thoi_gian > 0 and self.running:
            time.sleep(1)
            self.thoi_gian -= 1
        if self.running:
            self.nop_bai()

    def cap_nhat_timer(self):
        phut = self.thoi_gian // 60
        giay = self.thoi_gian % 60
        self.lbl_timer.config(text=f"⏰ {phut:02d}:{giay:02d}")
        if self.running:
            self.root.after(1000, self.cap_nhat_timer)

    # ---------- NỘP BÀI ----------
    def nop_bai(self):
        self.running = False
        self.luu_cau_hien_tai()

        dung = 0
        for q, ans in zip(self.cau_hoi_list, self.cau_tra_loi):
            if sorted([a.lower() for a in ans]) == sorted(q["dap_an"]):
                dung += 1

        tong = len(self.cau_hoi_list)
        diem = round((dung / tong) * 10, 2)

        if diem >= 8:
            loai = "Giỏi"
        elif diem >= 6.5:
            loai = "Khá"
        elif diem >= 5:
            loai = "Trung bình"
        else:
            loai = "Yếu"

        luu_ket_qua(self.ten, self.cau_tra_loi, diem, dung, tong, loai)
        messagebox.showinfo("Kết quả",
            f"Họ tên: {self.ten}\nSố câu đúng: {dung}/{tong}\nĐiểm: {diem}\nXếp loại: {loai}")
        self.root.destroy()

# ================== CHẠY CHƯƠNG TRÌNH ==================
if __name__ == "__main__":
    root = tk.Tk()
    app = ThiApp(root)
    root.mainloop()
