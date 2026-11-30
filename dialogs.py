from theme import Theme
import customtkinter as ctk

NAVY = Theme.NAVY
WHITE = Theme.WHITE
GREEN = Theme.SUCCESS
RED = Theme.DANGER
GRAY = Theme.GRAY


class Dialog(ctk.CTkToplevel):

    def __init__(self, parent, title, message, kind):
        super().__init__(parent)

        self.result = False
        self.withdraw()
        self.title("EasyMart")
        self.configure(fg_color=WHITE)
        self.resizable(False, False)
        self.transient(parent)

        color = GREEN if kind == "info" else RED

        header = ctk.CTkFrame(
            self, fg_color=NAVY, corner_radius=0
        )
        header.pack(fill="x")

        ctk.CTkLabel(
            header, text="EasyMart",
            text_color=WHITE,
            font=("Segoe UI", 18, "bold")
        ).pack(anchor="w", padx=20, pady=12)

        circle = ctk.CTkFrame(
            self, width=60, height=60,
            corner_radius=30, fg_color=color
        )
        circle.pack(pady=(20, 8))
        circle.pack_propagate(False)

        symbol = {
            "info": "\u2713",
            "error": "!",
            "confirm": "?"
        }.get(kind, "i")

        ctk.CTkLabel(
            circle, text=symbol,
            text_color=WHITE,
            font=("Segoe UI", 32, "bold")
        ).place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            self, text=title,
            text_color=NAVY,
            font=("Segoe UI", 23, "bold")
        ).pack(pady=8)

        ctk.CTkLabel(
            self, text=message,
            text_color=GRAY,
            font=("Segoe UI", 14),
            wraplength=390
        ).pack(padx=20, pady=8)

        buttons = ctk.CTkFrame(
            self, fg_color="transparent"
        )
        buttons.pack(side="bottom", pady=20)

        if kind == "confirm":

            ctk.CTkButton(
                buttons, text="Cancel",
                fg_color=Theme.SECONDARY,
                hover_color=Theme.SECONDARY_HOVER,
                text_color=NAVY,
                width=160, height=42,
                command=lambda: self.finish(False)
            ).pack(side="left", padx=6)

            ctk.CTkButton(
                buttons, text="Delete",
                fg_color=RED,
                hover_color=Theme.DANGER_HOVER,
                width=160, height=42,
                command=lambda: self.finish(True)
            ).pack(side="left", padx=6)

        else:

            ctk.CTkButton(
                buttons,
                text="Continue" if kind == "info" else "OK",
                fg_color=Theme.PRIMARY,
                hover_color=Theme.PRIMARY_HOVER,
                width=320, height=42,
                command=lambda: self.finish(True)
            ).pack()

        self.protocol(
            "WM_DELETE_WINDOW",
            lambda: self.finish(False)
        )

        self.bind(
            "<Escape>",
            lambda event: self.finish(False)
        )

        parent.update_idletasks()

        x = parent.winfo_rootx() + (
            parent.winfo_width() - 460
        ) // 2

        y = parent.winfo_rooty() + (
            parent.winfo_height() - 340
        ) // 2

        self.geometry(
            f"460x340+{max(0,x)}+{max(0,y)}"
        )

        self.deiconify()
        self.wait_visibility()
        self.grab_set()
        self.focus_set()

    def finish(self, result):
        self.result = result
        self.destroy()


class MessageBox:

    @staticmethod
    def show(parent, title, message, kind):
        dialog = Dialog(parent, title, message, kind)
        parent.wait_window(dialog)
        return dialog.result

    @staticmethod
    def showinfo(title, message, parent):
        return MessageBox.show(
            parent, title, message, "info"
        )

    @staticmethod
    def showerror(title, message, parent):
        return MessageBox.show(
            parent, title, message, "error"
        )

    @staticmethod
    def askyesno(title, message, parent):
        return MessageBox.show(
            parent, title, message, "confirm"
        )


class Toast:

    @staticmethod
    def show(parent, message):

        old_timer = getattr(parent, "_toast_timer", None)

        if old_timer is not None:
            parent.after_cancel(old_timer)

        old = getattr(parent, "_active_toast", None)

        if old is not None and old.winfo_exists():
            old.destroy()

        toast = ctk.CTkFrame(
            parent,
            fg_color=NAVY,
            corner_radius=12,
            border_width=1,
            border_color=GREEN
        )

        parent._active_toast = toast

        ctk.CTkLabel(
            toast,
            text="\u2713  Added to Cart",
            font=("Segoe UI", 16, "bold"),
            text_color="#86EFAC"
        ).pack(anchor="w", padx=18, pady=(12, 2))

        ctk.CTkLabel(
            toast, text=message,
            text_color=WHITE,
            wraplength=280
        ).pack(anchor="w", padx=18, pady=(0, 12))

        toast.place(
            relx=0.98, rely=0.04,
            anchor="ne"
        )

        toast.lift()

        def close():
            parent._toast_timer = None
            if toast.winfo_exists():
                toast.destroy()

        parent._toast_timer = parent.after(2000, close)
