"""
Overlay UI for Master Duel

Displays play suggestions with branching logic for negates and interruptions.
"""

import tkinter as tk
from tkinter import ttk
import threading
import time
import sys
from dataclasses import dataclass, field
from typing import Callable, Optional
from pathlib import Path

if sys.platform == "win32":
    import win32gui
    import win32con


@dataclass
class Suggestion:
    """A play suggestion to display."""
    card: str
    action: str
    reasoning: str
    confidence: float
    win_rate: float
    position: Optional[tuple[int, int]] = None
    handtrap_warning: Optional[str] = None
    archetype: str = "Generic"
    available: bool = True
    banlist_note: Optional[str] = None  # LIMITED, SEMI-LIMITED warnings


@dataclass
class CardHighlight:
    """A card to highlight on screen."""
    name: str
    x: int
    y: int
    width: int
    height: int
    color: str
    priority: int


class HighlightOverlay:
    """Fullscreen transparent overlay for highlighting cards."""

    def __init__(self, parent_root):
        self.highlights: list[CardHighlight] = []
        self.enabled = True

        self.window = tk.Toplevel(parent_root)
        self.window.title("MD Highlights")
        self.window.attributes("-topmost", True)
        self.window.attributes("-alpha", 0.7)
        self.window.overrideredirect(True)

        self.screen_width = self.window.winfo_screenwidth()
        self.screen_height = self.window.winfo_screenheight()
        self.window.geometry(f"{self.screen_width}x{self.screen_height}+0+0")

        self.window.attributes("-transparentcolor", "black")
        self.window.configure(bg="black")

        self.canvas = tk.Canvas(
            self.window, width=self.screen_width, height=self.screen_height,
            bg="black", highlightthickness=0
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        if sys.platform == "win32":
            self._make_click_through()

    def _make_click_through(self):
        try:
            hwnd = self.window.winfo_id()
            ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
            win32gui.SetWindowLong(
                hwnd, win32con.GWL_EXSTYLE,
                ex_style | win32con.WS_EX_LAYERED | win32con.WS_EX_TRANSPARENT
            )
        except Exception as e:
            print(f"Click-through error: {e}")

    def update_highlights(self, highlights: list[CardHighlight]):
        self.highlights = highlights
        self._redraw()

    def _redraw(self):
        self.canvas.delete("all")
        if not self.enabled:
            return

        for hl in self.highlights:
            colors = {1: "#00ff00", 2: "#ffff00", 3: "#ff8800"}
            color = colors.get(hl.priority, "#ffffff")

            self.canvas.create_rectangle(
                hl.x, hl.y, hl.x + hl.width, hl.y + hl.height,
                outline=color, width=4, fill=""
            )
            self.canvas.create_oval(
                hl.x - 15, hl.y - 15, hl.x + 15, hl.y + 15,
                fill=color, outline=""
            )
            self.canvas.create_text(
                hl.x, hl.y, text=str(hl.priority),
                fill="black", font=("Arial", 12, "bold")
            )
            self.canvas.create_rectangle(
                hl.x, hl.y + hl.height,
                hl.x + hl.width, hl.y + hl.height + 25,
                fill=color, outline=""
            )
            self.canvas.create_text(
                hl.x + hl.width // 2, hl.y + hl.height + 12,
                text=hl.name[:20], fill="black", font=("Arial", 9, "bold")
            )

    def toggle(self):
        self.enabled = not self.enabled
        self._redraw()

    def show(self):
        self.enabled = True
        self.window.deiconify()
        self._redraw()

    def hide(self):
        self.enabled = False
        self.canvas.delete("all")


class DeckSelector:
    """Dropdown for selecting your deck archetype."""

    ARCHETYPES = [
        ("Auto-Detect", "auto"),
        ("Snake-Eye", "Snake-Eye"),
        ("Tenpai Dragon", "Tenpai Dragon"),
        ("Yubel", "Yubel"),
        ("Branded/Despia", "Branded"),
        ("Labrynth", "Labrynth"),
        ("Kashtira", "Kashtira"),
        ("Sky Striker", "Sky Striker"),
        ("Spright", "Spright"),
        ("Tearlaments", "Tearlaments"),
        ("Vanquish Soul", "Vanquish Soul"),
        ("Rescue-ACE", "Rescue-ACE"),
        ("Marincess", "Marincess"),
        ("Salamangreat", "Salamangreat"),
        ("Eldlich", "Eldlich"),
        ("Tri-Brigade", "Tri-Brigade"),
        ("Phantom Knights", "Phantom Knights"),
        ("Swordsoul", "Swordsoul"),
        ("Floowandereeze", "Floowandereeze"),
        ("Runick", "Runick"),
        ("K9", "K9"),
        ("Kewl Tune", "Kewl Tune"),
        ("Dracotail", "Dracotail"),
        ("Blue-Eyes", "Blue-Eyes"),
        ("Dark Magician", "Dark Magician"),
        ("Hero", "Hero"),
    ]

    def __init__(self, parent, bg_color, fg_color, accent_color, on_change=None):
        self.parent = parent
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.accent_color = accent_color
        self.on_change = on_change
        self.selected_archetype = "auto"

        self.frame = tk.Frame(parent, bg=bg_color)
        self._create_widgets()

    def _create_widgets(self):
        row = tk.Frame(self.frame, bg=self.bg_color)
        row.pack(fill=tk.X)

        tk.Label(
            row, text="My Deck:",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color, fg=self.fg_color
        ).pack(side=tk.LEFT)

        self.var = tk.StringVar(value="Auto-Detect")

        self.dropdown = ttk.Combobox(
            row,
            textvariable=self.var,
            values=[name for name, _ in self.ARCHETYPES],
            state="readonly",
            width=18,
            font=("Segoe UI", 8)
        )
        self.dropdown.pack(side=tk.LEFT, padx=5)
        self.dropdown.bind("<<ComboboxSelected>>", self._on_select)

        # Style the combobox
        style = ttk.Style()
        style.configure("TCombobox", fieldbackground="#333", background="#333")

    def _on_select(self, event=None):
        selected_name = self.var.get()
        for name, value in self.ARCHETYPES:
            if name == selected_name:
                self.selected_archetype = value
                break

        if self.on_change:
            self.on_change(self.selected_archetype)

    def get_selected(self) -> str:
        return self.selected_archetype

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class HandTrapPanel:
    """Panel for selecting hand traps to play around."""

    COMMON_HANDTRAPS = [
        ("Ash", "Ash Blossom & Joyous Spring"),
        ("Maxx C", "Maxx \"C\""),
        ("Nibiru", "Nibiru, the Primal Being"),
        ("Veiler", "Effect Veiler"),
        ("Imperm", "Infinite Impermanence"),
        ("Ogre", "Ghost Ogre & Snow Rabbit"),
        ("Droll", "Droll & Lock Bird"),
        ("Called", "Called by the Grave"),
        ("Crow", "D.D. Crow"),
        ("Gamma", "PSY-Framegear Gamma"),
    ]

    COMMON_NEGATES = [
        ("Baronne", "Baronne de Fleur"),
        ("Apollo", "Apollousa, Bow of the Goddess"),
        ("Solemn", "Solemn Judgment"),
        ("S.Drain", "Skill Drain"),
    ]

    def __init__(self, parent, bg_color, fg_color, accent_color):
        self.parent = parent
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.accent_color = accent_color

        self.active_handtraps: set[str] = set()
        self.active_negates: set[str] = set()
        self.on_change_callback: Optional[Callable] = None

        self.frame = tk.Frame(parent, bg=bg_color)
        self.expanded = False
        self._create_widgets()

    def _create_widgets(self):
        header = tk.Frame(self.frame, bg=self.bg_color)
        header.pack(fill=tk.X)

        self.toggle_btn = tk.Button(
            header, text="▶ Hand Traps / Negates",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color, fg=self.accent_color,
            bd=0, anchor=tk.W, command=self._toggle_expand
        )
        self.toggle_btn.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.count_label = tk.Label(
            header, text="(0)", font=("Segoe UI", 8),
            bg=self.bg_color, fg="#666"
        )
        self.count_label.pack(side=tk.RIGHT)

        self.content = tk.Frame(self.frame, bg=self.bg_color)

        # Hand traps
        tk.Label(self.content, text="Expect:", font=("Segoe UI", 8, "bold"),
                 bg=self.bg_color, fg=self.fg_color).pack(anchor=tk.W, pady=(5, 2))

        self.ht_frame = tk.Frame(self.content, bg=self.bg_color)
        self.ht_frame.pack(fill=tk.X)

        self.ht_buttons = {}
        row = tk.Frame(self.ht_frame, bg=self.bg_color)
        row.pack(fill=tk.X, pady=1)

        for i, (short, full) in enumerate(self.COMMON_HANDTRAPS):
            if i == 5:
                row = tk.Frame(self.ht_frame, bg=self.bg_color)
                row.pack(fill=tk.X, pady=1)

            btn = tk.Button(row, text=short, font=("Segoe UI", 7),
                           bg="#333", fg="#aaa", bd=0, padx=3, pady=1,
                           command=lambda f=full: self._toggle_ht(f))
            btn.pack(side=tk.LEFT, padx=1)
            self.ht_buttons[full] = btn

        # Presets
        presets = tk.Frame(self.content, bg=self.bg_color)
        presets.pack(fill=tk.X, pady=(5, 2))

        tk.Button(presets, text="Clear", font=("Segoe UI", 7),
                 bg="#442222", fg="#ff8888", bd=0, padx=4, pady=1,
                 command=self._clear_all).pack(side=tk.LEFT, padx=1)
        tk.Button(presets, text="Standard", font=("Segoe UI", 7),
                 bg="#224422", fg="#88ff88", bd=0, padx=4, pady=1,
                 command=self._set_standard).pack(side=tk.LEFT, padx=1)
        tk.Button(presets, text="Maxx C", font=("Segoe UI", 7),
                 bg="#442244", fg="#ff88ff", bd=0, padx=4, pady=1,
                 command=self._set_maxx_c).pack(side=tk.LEFT, padx=1)

    def _toggle_expand(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.content.pack(fill=tk.X, pady=3)
            self.toggle_btn.configure(text="▼ Hand Traps / Negates")
        else:
            self.content.pack_forget()
            self.toggle_btn.configure(text="▶ Hand Traps / Negates")

    def _toggle_ht(self, name):
        if name in self.active_handtraps:
            self.active_handtraps.remove(name)
            self.ht_buttons[name].configure(bg="#333", fg="#aaa")
        else:
            self.active_handtraps.add(name)
            self.ht_buttons[name].configure(bg="#ff4444", fg="white")
        self._update_count()
        if self.on_change_callback:
            self.on_change_callback()

    def _clear_all(self):
        for name in list(self.active_handtraps):
            self._toggle_ht(name)

    def _set_standard(self):
        self._clear_all()
        for name in ["Ash Blossom & Joyous Spring", "Effect Veiler", "Infinite Impermanence"]:
            if name not in self.active_handtraps:
                self._toggle_ht(name)

    def _set_maxx_c(self):
        self._clear_all()
        self._toggle_ht("Maxx \"C\"")

    def _update_count(self):
        self.count_label.configure(text=f"({len(self.active_handtraps)})")

    def get_active(self):
        return self.active_handtraps.copy(), self.active_negates.copy()

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class BranchingPanel:
    """Panel showing current branch path and allowing navigation."""

    def __init__(self, parent, bg_color, fg_color, accent_color, on_branch_callback):
        self.parent = parent
        self.bg_color = bg_color
        self.fg_color = fg_color
        self.accent_color = accent_color
        self.on_branch = on_branch_callback

        self.frame = tk.Frame(parent, bg=bg_color)
        self.branch_history: list[tuple[str, str]] = []  # (card, outcome)
        self._create_widgets()

    def _create_widgets(self):
        self.header = tk.Frame(self.frame, bg=self.bg_color)
        self.header.pack(fill=tk.X)

        self.path_label = tk.Label(
            self.header, text="Main Line",
            font=("Segoe UI", 9, "bold"),
            bg=self.bg_color, fg=self.accent_color
        )
        self.path_label.pack(side=tk.LEFT)

        self.back_btn = tk.Button(
            self.header, text="← Back",
            font=("Segoe UI", 8),
            bg="#333", fg="#aaa", bd=0, padx=4,
            command=self._go_back,
            state=tk.DISABLED
        )
        self.back_btn.pack(side=tk.RIGHT, padx=2)

        self.reset_btn = tk.Button(
            self.header, text="Reset",
            font=("Segoe UI", 8),
            bg="#333", fg="#aaa", bd=0, padx=4,
            command=self._reset
        )
        self.reset_btn.pack(side=tk.RIGHT, padx=2)

        # Branch path display
        self.path_frame = tk.Frame(self.frame, bg=self.bg_color)
        self.path_frame.pack(fill=tk.X, pady=2)

    def add_branch(self, card: str, outcome: str):
        """Add a branch to the history."""
        self.branch_history.append((card, outcome))
        self._update_display()
        self.back_btn.configure(state=tk.NORMAL)

    def _go_back(self):
        if self.branch_history:
            self.branch_history.pop()
            self._update_display()
            if not self.branch_history:
                self.back_btn.configure(state=tk.DISABLED)
            self.on_branch(None, "back")

    def _reset(self):
        self.branch_history = []
        self._update_display()
        self.back_btn.configure(state=tk.DISABLED)
        self.on_branch(None, "reset")

    def _update_display(self):
        # Clear path display
        for w in self.path_frame.winfo_children():
            w.destroy()

        if not self.branch_history:
            self.path_label.configure(text="Main Line")
            return

        self.path_label.configure(text="Branch:")

        for i, (card, outcome) in enumerate(self.branch_history):
            if i > 0:
                tk.Label(self.path_frame, text="→", font=("Segoe UI", 8),
                        bg=self.bg_color, fg="#666").pack(side=tk.LEFT)

            outcome_colors = {
                "negated": "#ff4444",
                "ash": "#ff8844",
                "nibiru": "#ff44ff",
                "resolved": "#44ff44",
            }
            color = outcome_colors.get(outcome, "#aaa")

            short_card = card[:15] + "..." if len(card) > 15 else card
            tk.Label(
                self.path_frame,
                text=f"{short_card} ({outcome})",
                font=("Segoe UI", 7),
                bg="#333", fg=color, padx=3
            ).pack(side=tk.LEFT, padx=1)

    def get_history(self):
        return self.branch_history.copy()

    def pack(self, **kwargs):
        self.frame.pack(**kwargs)


class OverlayWindow:
    """Main overlay window with branching support."""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("MD Overlay")

        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.92)
        self.root.overrideredirect(True)

        screen_width = self.root.winfo_screenwidth()
        self.root.geometry(f"420x650+{screen_width - 440}+20")

        # Colors
        self.bg_color = "#1a1a2e"
        self.fg_color = "#eaeaea"
        self.accent_color = "#e94560"
        self.success_color = "#00ff00"
        self.warning_color = "#ffff00"
        self.secondary_color = "#ff8800"

        self.root.configure(bg=self.bg_color)

        self.highlight_overlay = HighlightOverlay(self.root)

        self._create_widgets()

        self.suggestions: list[Suggestion] = []
        self.card_positions: dict = {}
        self.available_cards: list[str] = []
        self.is_visible = True
        self.is_minimized = False
        self.highlights_enabled = True
        self.update_callback: Optional[Callable] = None
        self.branch_callback: Optional[Callable] = None

    def _create_widgets(self):
        # Header
        header = tk.Frame(self.root, bg=self.bg_color)
        header.pack(fill=tk.X, padx=10, pady=5)

        title = tk.Label(header, text="MD Overlay", font=("Segoe UI", 14, "bold"),
                        bg=self.bg_color, fg=self.accent_color)
        title.pack(side=tk.LEFT)

        btn_frame = tk.Frame(header, bg=self.bg_color)
        btn_frame.pack(side=tk.RIGHT)

        self.hl_btn = tk.Button(btn_frame, text="◎", font=("Segoe UI", 12),
                               bg=self.bg_color, fg=self.success_color, bd=0,
                               command=self.toggle_highlights)
        self.hl_btn.pack(side=tk.LEFT, padx=2)

        self.min_btn = tk.Button(btn_frame, text="─", font=("Segoe UI", 10),
                                bg=self.bg_color, fg=self.fg_color, bd=0,
                                command=self.toggle_minimize)
        self.min_btn.pack(side=tk.LEFT, padx=2)

        tk.Button(btn_frame, text="⟳", font=("Segoe UI", 12),
                 bg=self.bg_color, fg=self.fg_color, bd=0,
                 command=self.refresh).pack(side=tk.LEFT, padx=2)

        tk.Button(btn_frame, text="×", font=("Segoe UI", 14),
                 bg=self.bg_color, fg=self.fg_color, bd=0,
                 command=self.hide).pack(side=tk.LEFT, padx=2)

        # Status
        self.status_frame = tk.Frame(self.root, bg=self.bg_color)
        self.status_frame.pack(fill=tk.X, padx=10)

        self.status_label = tk.Label(self.status_frame, text="● Ready",
                                    font=("Segoe UI", 9), bg=self.bg_color,
                                    fg=self.success_color)
        self.status_label.pack(side=tk.LEFT)

        tk.Frame(self.root, height=1, bg="#333").pack(fill=tk.X, padx=10, pady=3)

        # Deck selector
        self.deck_selector = DeckSelector(
            self.root, self.bg_color, self.fg_color, self.accent_color,
            on_change=self._on_deck_change
        )
        self.deck_selector.pack(fill=tk.X, padx=10, pady=(0, 3))

        # Hand trap panel
        self.handtrap_panel = HandTrapPanel(
            self.root, self.bg_color, self.fg_color, self.accent_color
        )
        self.handtrap_panel.on_change_callback = self.refresh
        self.handtrap_panel.pack(fill=tk.X, padx=10)

        tk.Frame(self.root, height=1, bg="#333").pack(fill=tk.X, padx=10, pady=3)

        # Branching panel
        self.branch_panel = BranchingPanel(
            self.root, self.bg_color, self.fg_color, self.accent_color,
            self._on_branch_change
        )
        self.branch_panel.pack(fill=tk.X, padx=10)

        tk.Frame(self.root, height=1, bg="#333").pack(fill=tk.X, padx=10, pady=3)

        # Scrollable suggestions area
        self.canvas = tk.Canvas(self.root, bg=self.bg_color, highlightthickness=0)
        self.scrollbar = tk.Scrollbar(self.root, orient=tk.VERTICAL, command=self.canvas.yview)
        self.suggestions_frame = tk.Frame(self.canvas, bg=self.bg_color)

        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)

        self.canvas_window = self.canvas.create_window((0, 0), window=self.suggestions_frame, anchor=tk.NW)

        self.suggestions_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

        # Mouse wheel scrolling
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # Placeholder
        self.placeholder = tk.Label(
            self.suggestions_frame,
            text="Waiting for game state...\n\nClick outcomes on suggestions\nto see branching plays.",
            font=("Segoe UI", 10), bg=self.bg_color, fg="#666", justify=tk.CENTER
        )
        self.placeholder.pack(expand=True, pady=50)

        # Footer
        footer = tk.Frame(self.root, bg=self.bg_color)
        footer.pack(fill=tk.X, padx=10, pady=3)

        tk.Label(footer, text="Click [Ash'd] [Negated] [Nibiru] on cards to see recovery plays",
                font=("Segoe UI", 7), bg=self.bg_color, fg="#888").pack()

        # Draggable header
        for w in [header, title]:
            w.bind("<Button-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

    def _on_frame_configure(self, event):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def _start_drag(self, event):
        self._drag_x = event.x
        self._drag_y = event.y

    def _on_drag(self, event):
        x = self.root.winfo_x() + event.x - self._drag_x
        y = self.root.winfo_y() + event.y - self._drag_y
        self.root.geometry(f"+{x}+{y}")

    def _on_branch_change(self, card, outcome):
        """Handle branch navigation."""
        if self.branch_callback:
            self.branch_callback(card, outcome)

    def toggle_minimize(self):
        self.is_minimized = not self.is_minimized
        if self.is_minimized:
            self.canvas.pack_forget()
            self.scrollbar.pack_forget()
            self.status_frame.pack_forget()
            self.handtrap_panel.frame.pack_forget()
            self.branch_panel.frame.pack_forget()
            self.root.geometry("420x50")
            self.min_btn.configure(text="□")
        else:
            self.status_frame.pack(fill=tk.X, padx=10)
            self.handtrap_panel.pack(fill=tk.X, padx=10)
            self.branch_panel.pack(fill=tk.X, padx=10)
            self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=5)
            self.root.geometry("420x650")
            self.min_btn.configure(text="─")

    def toggle_highlights(self):
        self.highlights_enabled = not self.highlights_enabled
        self.highlight_overlay.toggle()
        self.hl_btn.configure(fg=self.success_color if self.highlights_enabled else "#666")

    def show(self):
        self.is_visible = True
        self.root.deiconify()
        if self.highlights_enabled:
            self.highlight_overlay.show()

    def hide(self):
        self.is_visible = False
        self.root.withdraw()
        self.highlight_overlay.hide()

    def toggle(self):
        self.hide() if self.is_visible else self.show()

    def refresh(self):
        if self.update_callback:
            self.set_status("Scanning...", "warning")
            threading.Thread(target=self.update_callback, daemon=True).start()

    def set_status(self, text, status_type="info"):
        colors = {"success": self.success_color, "warning": self.warning_color,
                 "error": self.accent_color, "info": self.fg_color}
        self.status_label.configure(text=f"● {text}", fg=colors.get(status_type, self.fg_color))

    def set_card_positions(self, positions):
        self.card_positions = positions

    def set_available_cards(self, cards):
        self.available_cards = cards

    def get_active_handtraps(self):
        return self.handtrap_panel.get_active()

    def get_selected_deck(self) -> str:
        return self.deck_selector.get_selected()

    def _on_deck_change(self, archetype: str):
        if archetype == "auto":
            self.set_status("Deck: Auto-Detect", "info")
        else:
            self.set_status(f"Deck: {archetype}", "success")
        self.refresh()

    def update_suggestions(self, suggestions: list[Suggestion], is_branch: bool = False):
        self.suggestions = suggestions

        for w in self.suggestions_frame.winfo_children():
            w.destroy()

        if not suggestions:
            tk.Label(self.suggestions_frame,
                    text="No recovery plays available\nfrom this position." if is_branch else "No suggestions available",
                    font=("Segoe UI", 10), bg=self.bg_color, fg="#666",
                    justify=tk.CENTER).pack(expand=True, pady=50)
            self.set_status("No plays found", "warning")
            self.highlight_overlay.update_highlights([])
            return

        status = f"Recovery options: {len(suggestions)}" if is_branch else f"Suggestions: {len(suggestions)}"
        self.set_status(status, "success")

        highlights = []
        for i, sugg in enumerate(suggestions[:6]):
            self._create_suggestion_card(sugg, i + 1, is_branch)

            if sugg.card in self.card_positions:
                x, y, w, h = self.card_positions[sugg.card]
                highlights.append(CardHighlight(
                    name=sugg.card, x=x, y=y, width=w, height=h,
                    color=[self.success_color, self.warning_color, self.secondary_color][min(i, 2)],
                    priority=i + 1
                ))

        if self.highlights_enabled:
            self.highlight_overlay.update_highlights(highlights)

    def _create_suggestion_card(self, sugg: Suggestion, rank: int, is_branch: bool = False):
        colors = {1: self.success_color, 2: self.warning_color, 3: self.secondary_color}
        rank_color = colors.get(rank, self.fg_color)

        # Dim unavailable cards
        card_bg = "#252540" if sugg.available else "#1a1a25"
        text_fg = self.fg_color if sugg.available else "#666"

        card = tk.Frame(self.suggestions_frame, bg=card_bg,
                       highlightbackground=rank_color, highlightthickness=2)
        card.pack(fill=tk.X, pady=2, padx=2)

        # Header row
        header = tk.Frame(card, bg=card_bg)
        header.pack(fill=tk.X, padx=8, pady=(6, 2))

        tk.Label(header, text=f"#{rank}", font=("Segoe UI", 10, "bold"),
                bg=card_bg, fg=rank_color).pack(side=tk.LEFT)

        tk.Label(header, text=sugg.action.upper(), font=("Segoe UI", 8, "bold"),
                bg=card_bg, fg=rank_color).pack(side=tk.LEFT, padx=6)

        if not sugg.available:
            tk.Label(header, text="(not in hand)", font=("Segoe UI", 7),
                    bg=card_bg, fg="#666").pack(side=tk.LEFT, padx=4)

        tk.Label(header, text=f"{sugg.confidence:.0%}", font=("Segoe UI", 8, "bold"),
                bg=card_bg, fg=rank_color).pack(side=tk.RIGHT)

        # Card name
        tk.Label(card, text=sugg.card, font=("Segoe UI", 10, "bold"),
                bg=card_bg, fg=text_fg, anchor=tk.W).pack(fill=tk.X, padx=8)

        # Reasoning
        tk.Label(card, text=sugg.reasoning, font=("Segoe UI", 8),
                bg=card_bg, fg="#aaa" if sugg.available else "#555",
                anchor=tk.W, wraplength=380).pack(fill=tk.X, padx=8, pady=(2, 4))

        # Banlist warning if present
        if sugg.banlist_note:
            banlist_frame = tk.Frame(card, bg="#443322")
            banlist_frame.pack(fill=tk.X, padx=4, pady=(0, 2))
            tk.Label(banlist_frame, text="[MD] " + sugg.banlist_note,
                    font=("Segoe UI", 7, "bold"), bg="#443322", fg="#ffaa44",
                    anchor=tk.W).pack(fill=tk.X, padx=4, pady=2)

        # Hand trap warning if present
        if sugg.handtrap_warning:
            warn_frame = tk.Frame(card, bg="#442222")
            warn_frame.pack(fill=tk.X, padx=4, pady=(0, 4))
            tk.Label(warn_frame, text="!! " + sugg.handtrap_warning,
                    font=("Segoe UI", 7), bg="#442222", fg="#ff8888",
                    anchor=tk.W, wraplength=380).pack(fill=tk.X, padx=4, pady=2)

        # Outcome buttons (only for main suggestions, not recovery)
        if not is_branch:
            btn_frame = tk.Frame(card, bg=card_bg)
            btn_frame.pack(fill=tk.X, padx=8, pady=(0, 6))

            tk.Label(btn_frame, text="What happened?", font=("Segoe UI", 7),
                    bg=card_bg, fg="#666").pack(side=tk.LEFT)

            outcomes = [
                ("✓ Resolved", "resolved", "#44aa44"),
                ("✗ Ash'd", "ash", "#ff8844"),
                ("✗ Negated", "negated", "#ff4444"),
                ("☢ Nibiru", "nibiru", "#ff44ff"),
            ]

            for text, outcome, color in outcomes:
                btn = tk.Button(
                    btn_frame, text=text, font=("Segoe UI", 7),
                    bg="#333", fg=color, bd=0, padx=4, pady=1,
                    command=lambda c=sugg.card, o=outcome: self._on_outcome_click(c, o)
                )
                btn.pack(side=tk.LEFT, padx=2)

    def _on_outcome_click(self, card: str, outcome: str):
        """Handle when user clicks an outcome button."""
        self.branch_panel.add_branch(card, outcome)

        if self.branch_callback:
            self.branch_callback(card, outcome)

    def run(self):
        self.root.mainloop()


class OverlayController:
    """Controller with branching support."""

    def __init__(self, ocr_system, matcher):
        self.ocr = ocr_system
        self.matcher = matcher
        self.overlay = OverlayWindow()
        self.overlay.update_callback = self._update_suggestions
        self.overlay.branch_callback = self._handle_branch

        self.running = False
        self.current_hand: list[str] = []
        self.current_gy: list[str] = []

        # Import decision tree
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent))
        from matcher.decision_tree import DecisionTree
        self.decision_tree = DecisionTree()

    def _update_suggestions(self):
        try:
            board_state = self.ocr.read_board_state()

            # Store available cards for branching
            self.current_hand = [c.name for c in board_state.hand]
            self.current_gy = board_state.graveyard

            self.overlay.set_available_cards(self.current_hand)

            card_positions = {}
            for card in board_state.player_monsters + board_state.player_spells:
                card_positions[card.name] = (card.position[0], card.position[1], 120, 140)
            for card in board_state.hand:
                card_positions[card.name] = (card.position[0], card.position[1], 100, 130)

            self.overlay.root.after(0, lambda: self.overlay.set_card_positions(card_positions))

            from matcher.state_matcher import BoardStateQuery
            query = BoardStateQuery(
                player_monsters=[c.name for c in board_state.player_monsters],
                player_spells=[c.name for c in board_state.player_spells],
                opponent_monsters=[c.name for c in board_state.opponent_monsters],
                opponent_spells=[c.name for c in board_state.opponent_spells],
                hand=[c.name for c in board_state.hand],
                graveyard=board_state.graveyard,
                banished=board_state.banished
            )

            suggestions = self.matcher.suggest_plays(query)

            # Apply hand trap filtering
            active_ht, _ = self.overlay.get_active_handtraps()
            if active_ht:
                from data.handtraps import filter_suggestions_for_handtraps
                suggestions = filter_suggestions_for_handtraps(suggestions, list(active_ht))

            display_suggestions = [
                Suggestion(
                    card=s["card"], action=s["action"], reasoning=s["reasoning"],
                    confidence=s["confidence"], win_rate=s["win_rate"],
                    position=card_positions.get(s["card"]),
                    handtrap_warning=s.get("handtrap_warning"),
                    archetype=s.get("archetype", "Generic"),
                    available=True,
                    banlist_note=s.get("banlist_note")
                )
                for s in suggestions
            ]

            self.overlay.root.after(0, lambda: self.overlay.update_suggestions(display_suggestions))

        except Exception as e:
            error_msg = str(e)
            self.overlay.root.after(0, lambda msg=error_msg: self.overlay.set_status(f"Error: {msg}", "error"))

    def _handle_branch(self, card: str, outcome: str):
        """Handle branching when user clicks an outcome."""
        if outcome in ["back", "reset"]:
            # Refresh main suggestions
            self._update_suggestions()
            return

        from matcher.decision_tree import PlayOutcome

        # Update archetype from user selection
        selected_deck = self.overlay.get_selected_deck()
        self.decision_tree.set_archetype(selected_deck)

        available = self.current_hand + self.current_gy

        # If resolved, show combo continuation (next plays)
        if outcome == "resolved":
            combo_plays = self.decision_tree.get_combo_continuation(card, available)

            combo_suggestions = [
                Suggestion(
                    card=p["card"],
                    action=p["action"],
                    reasoning=p["reasoning"],
                    confidence=p["confidence"],
                    win_rate=0.6,
                    handtrap_warning=None,
                    archetype=p.get("archetype", "Generic"),
                    available=p.get("available", False),
                    banlist_note=p.get("banlist_note")
                )
                for p in combo_plays
            ]

            self.overlay.root.after(0, lambda: self.overlay.update_suggestions(combo_suggestions, is_branch=True))
            return

        # Otherwise, show recovery plays for interruptions
        outcome_map = {
            "ash": PlayOutcome.ASH,
            "negated": PlayOutcome.NEGATED,
            "nibiru": PlayOutcome.NIBIRU,
            "veiler": PlayOutcome.VEILER,
            "imperm": PlayOutcome.IMPERM,
        }

        play_outcome = outcome_map.get(outcome, PlayOutcome.NEGATED)

        recovery_plays = self.decision_tree.get_recovery_plays(card, play_outcome, available)

        recovery_suggestions = [
            Suggestion(
                card=p["card"],
                action=p["action"],
                reasoning=p["reasoning"],
                confidence=p["confidence"],
                win_rate=0.5,
                handtrap_warning=None,
                archetype=p.get("archetype", "Generic"),
                available=p.get("available", False),
                banlist_note=p.get("banlist_note")
            )
            for p in recovery_plays
        ]

        self.overlay.root.after(0, lambda: self.overlay.update_suggestions(recovery_suggestions, is_branch=True))

    def _auto_scan_loop(self):
        while self.running:
            if self.overlay.is_visible:
                self._update_suggestions()
            time.sleep(5)

    def start(self, auto_scan: bool = True):
        self.running = True
        if auto_scan:
            threading.Thread(target=self._auto_scan_loop, daemon=True).start()
        self._register_hotkeys()
        self.overlay.run()

    def stop(self):
        self.running = False
        self.overlay.root.quit()

    def _register_hotkeys(self):
        self.overlay.root.bind("<Control-Shift-O>", lambda e: self.overlay.toggle())
        self.overlay.root.bind("<Control-Shift-o>", lambda e: self.overlay.toggle())
        self.overlay.root.bind("<Control-Shift-R>", lambda e: self.overlay.refresh())
        self.overlay.root.bind("<Control-Shift-r>", lambda e: self.overlay.refresh())
        self.overlay.root.bind("<Control-Shift-H>", lambda e: self.overlay.toggle_highlights())
        self.overlay.root.bind("<Control-Shift-h>", lambda e: self.overlay.toggle_highlights())


def main():
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    from ocr.card_ocr import MasterDuelOCR
    from matcher.state_matcher import StateMatcher

    print("Initializing...")
    ocr = MasterDuelOCR()
    matcher = StateMatcher()

    print("Starting overlay with branching support...")
    controller = OverlayController(ocr, matcher)
    controller.start()


if __name__ == "__main__":
    main()
