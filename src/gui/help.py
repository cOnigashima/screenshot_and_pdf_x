"""Simple help/quickstart overlay."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


HELP_TEXT = """クイックスタート:
1. 「キャプチャ範囲を指定」でドラッグして保存
2. ドライランでプレビュー確認（黒画面なら権限を確認）
3. 枚数・待機秒・ページ送りを設定して開始
4. 緊急停止は0.5秒以内に応答

macOS権限:
- System Settings > Privacy & Security > Screen Recording / Accessibility を許可
- 許可後にもう一度ドライランで確認

フォーカス注意:
- ページ送りがキーの場合、リーダーにフォーカスが戻っていることを確認
- クリック送り＋フォーカス復帰ONで安全に戻せます
"""


def show_help(master: tk.Misc) -> None:
    win = tk.Toplevel(master)
    win.title("ヘルプ / Quickstart")
    txt = tk.Text(win, width=70, height=15, wrap="word")
    txt.insert("1.0", HELP_TEXT)
    txt.configure(state="disabled")
    txt.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    ttk.Button(win, text="閉じる", command=win.destroy).pack(pady=6)
