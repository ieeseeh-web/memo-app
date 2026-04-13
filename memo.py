import tkinter as tk
from tkinter import ttk, messagebox
import json
import os
from datetime import datetime

DATA_FILE = os.path.join(os.path.dirname(__file__), "memos.json")


def load_memos():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []


def save_memos(memos):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(memos, f, ensure_ascii=False, indent=2)


def format_date(iso_str):
    try:
        dt = datetime.fromisoformat(iso_str)
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return ""


class MemoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("메모장")
        self.geometry("900x600")
        self.minsize(600, 400)
        self.configure(bg="#f0f2f5")

        self.memos = load_memos()
        self.current_index = None
        self.auto_save_job = None

        self._build_ui()
        self._refresh_list()

        self.bind("<Control-s>", lambda e: self._save_current())
        self.bind("<Command-s>", lambda e: self._save_current())
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── UI 구성 ─────────────────────────────────────────────
    def _build_ui(self):
        # ── 헤더
        header = tk.Frame(self, bg="#2c3e50", height=50)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header, text="메모장", bg="#2c3e50", fg="white",
            font=("AppleSDGothicNeo", 14, "bold")
        ).pack(side="left", padx=20, pady=10)

        tk.Button(
            header, text="+ 새 메모", bg="#3498db", fg="white",
            relief="flat", padx=12, pady=4,
            font=("AppleSDGothicNeo", 10),
            activebackground="#2980b9", activeforeground="white",
            cursor="hand2", command=self._new_memo
        ).pack(side="right", padx=16, pady=10)

        # ── 본문 (좌: 사이드바 / 우: 에디터)
        body = tk.Frame(self, bg="#f0f2f5")
        body.pack(fill="both", expand=True)

        self._build_sidebar(body)
        self._build_editor(body)

    def _build_sidebar(self, parent):
        sidebar = tk.Frame(parent, bg="white", width=260, bd=0,
                           highlightthickness=1,
                           highlightbackground="#dde1e7")
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        # 검색
        search_frame = tk.Frame(sidebar, bg="white", pady=8, padx=10)
        search_frame.pack(fill="x")

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_list())

        search_entry = tk.Entry(
            search_frame, textvariable=self.search_var,
            font=("AppleSDGothicNeo", 10), relief="solid", bd=1,
            highlightthickness=0
        )
        search_entry.insert(0, "")
        search_entry.pack(fill="x", ipady=5, padx=2)
        search_entry.bind("<FocusIn>", lambda e: search_entry.configure(highlightthickness=1, highlightbackground="#3498db", highlightcolor="#3498db"))
        search_entry.bind("<FocusOut>", lambda e: search_entry.configure(highlightthickness=0))

        # 구분선
        tk.Frame(sidebar, bg="#dde1e7", height=1).pack(fill="x")

        # 목록
        list_frame = tk.Frame(sidebar, bg="white")
        list_frame.pack(fill="both", expand=True)

        scrollbar = tk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            list_frame, yscrollcommand=scrollbar.set,
            font=("AppleSDGothicNeo", 10), relief="flat", bd=0,
            selectbackground="#eaf4fd", selectforeground="#2c3e50",
            activestyle="none", cursor="hand2"
        )
        self.listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)
        self.listbox.bind("<<ListboxSelect>>", self._on_select)

        # 메모 수
        self.count_label = tk.Label(
            sidebar, text="", bg="white", fg="#95a5a6",
            font=("AppleSDGothicNeo", 9), anchor="w", padx=14, pady=6
        )
        tk.Frame(sidebar, bg="#dde1e7", height=1).pack(fill="x")
        self.count_label.pack(fill="x")

    def _build_editor(self, parent):
        self.editor_frame = tk.Frame(parent, bg="white")
        self.editor_frame.pack(side="left", fill="both", expand=True)

        # 빈 화면
        self.empty_label = tk.Label(
            self.editor_frame,
            text="메모를 선택하거나 새로 만드세요",
            bg="white", fg="#bdc3c7",
            font=("AppleSDGothicNeo", 12)
        )
        self.empty_label.place(relx=0.5, rely=0.5, anchor="center")

        # 에디터 내부 (처음엔 숨김)
        self.inner_editor = tk.Frame(self.editor_frame, bg="white")

        # 툴바
        toolbar = tk.Frame(self.inner_editor, bg="white", bd=0,
                           highlightthickness=1,
                           highlightbackground="#dde1e7")
        toolbar.pack(fill="x")

        self.title_var = tk.StringVar()
        self.title_var.trace_add("write", lambda *_: self._schedule_autosave())

        title_entry = tk.Entry(
            toolbar, textvariable=self.title_var, relief="flat", bd=0,
            font=("AppleSDGothicNeo", 13, "bold"), fg="#2c3e50",
            bg="white"
        )
        title_entry.pack(side="left", fill="x", expand=True, padx=16, pady=12)

        tk.Button(
            toolbar, text="저장", bg="#27ae60", fg="white",
            relief="flat", padx=14, pady=4,
            font=("AppleSDGothicNeo", 10),
            activebackground="#219a52", activeforeground="white",
            cursor="hand2", command=self._save_current
        ).pack(side="right", padx=12, pady=10)

        tk.Button(
            toolbar, text="삭제", bg="#e74c3c", fg="white",
            relief="flat", padx=14, pady=4,
            font=("AppleSDGothicNeo", 10),
            activebackground="#c0392b", activeforeground="white",
            cursor="hand2", command=self._delete_current
        ).pack(side="right", padx=4, pady=10)

        # 구분선
        tk.Frame(self.inner_editor, bg="#dde1e7", height=1).pack(fill="x")

        # 본문
        text_frame = tk.Frame(self.inner_editor, bg="white")
        text_frame.pack(fill="both", expand=True)

        text_scroll = tk.Scrollbar(text_frame)
        text_scroll.pack(side="right", fill="y")

        self.text_area = tk.Text(
            text_frame, yscrollcommand=text_scroll.set,
            font=("AppleSDGothicNeo", 11), relief="flat", bd=0,
            padx=20, pady=16, fg="#34495e", wrap="word",
            insertbackground="#3498db"
        )
        self.text_area.pack(fill="both", expand=True)
        text_scroll.config(command=self.text_area.yview)
        self.text_area.bind("<KeyRelease>", lambda e: self._schedule_autosave())

        # 상태바
        self.status_label = tk.Label(
            self.inner_editor, text="", bg="#f8f9fa", fg="#95a5a6",
            font=("AppleSDGothicNeo", 9), anchor="e", padx=14, pady=4,
            bd=0, highlightthickness=1, highlightbackground="#dde1e7"
        )
        self.status_label.pack(fill="x")

    # ── 로직 ─────────────────────────────────────────────────
    def _refresh_list(self):
        query = self.search_var.get().lower()
        self.filtered = [
            (i, m) for i, m in enumerate(self.memos)
            if query in m.get("title", "").lower() or
               query in m.get("body", "").lower()
        ]

        self.listbox.delete(0, "end")
        for _, memo in self.filtered:
            title = memo.get("title") or "제목 없음"
            date = format_date(memo.get("updated_at", ""))
            self.listbox.insert("end", f"  {title}  •  {date}")

        self.count_label.config(text=f"  메모 {len(self.filtered)}개")

        # 현재 선택 복원
        if self.current_index is not None:
            for row, (orig_i, _) in enumerate(self.filtered):
                if orig_i == self.current_index:
                    self.listbox.selection_set(row)
                    break

    def _on_select(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        row = sel[0]
        orig_i, memo = self.filtered[row]
        self._load_memo(orig_i, memo)

    def _load_memo(self, orig_index, memo):
        self._cancel_autosave()
        self.current_index = orig_index

        self.empty_label.place_forget()
        self.inner_editor.place(relx=0, rely=0, relwidth=1, relheight=1)

        self.title_var.set(memo.get("title", ""))
        self.text_area.delete("1.0", "end")
        self.text_area.insert("1.0", memo.get("body", ""))
        self._update_status()

    def _new_memo(self):
        self._save_current(silent=True)
        memo = {
            "title": "",
            "body": "",
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
        }
        self.memos.insert(0, memo)
        save_memos(self.memos)
        self.current_index = 0
        self._refresh_list()
        self._load_memo(0, memo)
        # 제목 입력 포커스
        self.inner_editor.winfo_children()[0].winfo_children()[0].focus_set()

    def _save_current(self, silent=False):
        self._cancel_autosave()
        if self.current_index is None:
            return
        memo = self.memos[self.current_index]
        memo["title"] = self.title_var.get().strip()
        memo["body"] = self.text_area.get("1.0", "end-1c")
        memo["updated_at"] = datetime.now().isoformat()

        # 최근 수정순으로 맨 앞으로
        updated = self.memos.pop(self.current_index)
        self.memos.insert(0, updated)
        self.current_index = 0

        save_memos(self.memos)
        self._refresh_list()
        self._update_status()
        if not silent:
            self._flash_status("저장되었습니다")

    def _delete_current(self):
        if self.current_index is None:
            return
        title = self.memos[self.current_index].get("title") or "이 메모"
        if not messagebox.askyesno("삭제 확인", f"'{title}'을(를) 삭제할까요?"):
            return
        self.memos.pop(self.current_index)
        save_memos(self.memos)
        self.current_index = None
        self._cancel_autosave()
        self.inner_editor.place_forget()
        self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
        self._refresh_list()

    def _schedule_autosave(self):
        self._cancel_autosave()
        self.auto_save_job = self.after(1500, lambda: self._save_current(silent=True))

    def _cancel_autosave(self):
        if self.auto_save_job:
            self.after_cancel(self.auto_save_job)
            self.auto_save_job = None

    def _update_status(self):
        if self.current_index is None:
            return
        memo = self.memos[self.current_index]
        date = format_date(memo.get("updated_at", ""))
        body = self.text_area.get("1.0", "end-1c")
        chars = len(body)
        self.status_label.config(text=f"글자 수: {chars}  |  마지막 저장: {date}   ")

    def _flash_status(self, msg):
        orig = self.status_label.cget("text")
        self.status_label.config(text=f"  {msg}  ", fg="#27ae60")
        self.after(1800, lambda: self.status_label.config(
            text=orig, fg="#95a5a6"
        ))

    def _on_close(self):
        self._save_current(silent=True)
        self.destroy()


if __name__ == "__main__":
    app = MemoApp()
    app.mainloop()
