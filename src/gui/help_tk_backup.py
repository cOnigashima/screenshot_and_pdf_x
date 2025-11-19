"""Simple help/quickstart overlay."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


HELP_TEXT = """クイックスタート:
1. 「キャプチャ範囲を指定」でドラッグして保存
2. ドライランでプレビュー確認（黒画面なら権限を確認）
3. 枚数・待機秒・ページ送りを設定して開始
4. 緊急停止は0.5秒以内に応答

権限 (macOS):
- System Settings > Privacy & Security > Screen Recording / Accessibility を許可
- 「Permission」ダイアログから System Settings を開けます
- 許可後にドライラン再実行で確認

フォーカス・入力:
- キー送り: リーダーにフォーカスが戻っているか確認
- クリック送り: 右端中央 or 任意座標を使用。フォーカス復帰ONで安全クリック実行

重複/黒フレーム:
- 連続で同一フレーム/黒画面の場合はガードが発火します
- ダイアログでリトライ/停止を選択できます（セッション単位でリセット）

ディスク容量:
- 目安: PNG 1枚 ≒ 幅×高さ×3 byte。50枚なら約(幅×高さ×150) byte
- 「省サイズモード(JPEG)」をONにすると PDF が小さくなります
- 開始前に空き容量が少ないと警告が出ます

トラブルシュート:
- 黒画面: 権限未許可が多い。System Settings を開き、許可後はアプリを前面に戻して再試行
- 進まない/途中停止: ガードのリトライ回数を増やすか、待機秒を伸ばしてみてください
- PDF出力失敗: PNGの存在確認と保存先の書き込み権限をチェック
"""


def show_help(master: tk.Misc) -> None:
    win = tk.Toplevel(master)
    win.title("ヘルプ / Quickstart")
    txt = tk.Text(win, width=70, height=15, wrap="word")
    txt.insert("1.0", HELP_TEXT)
    txt.configure(state="disabled")
    txt.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
    ttk.Button(win, text="閉じる", command=win.destroy).pack(pady=6)
