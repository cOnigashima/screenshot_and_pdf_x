# Tkinter → PySide6 (Qt) 移行計画

**Branch**: `002-migration-qt` | **Date**: 2025-11-19
**Goal**: Tkinter GUI を PySide6 (Qt6) に全面移行し、より堅牢でメンテナンス性の高い UI 基盤に更新する

## 現状分析: 動いている Tkinter 骨格

### GUI ファイル構成 (7ファイル)

| ファイル | 行数 | 役割 | 主要な Tk 機能 |
|---------|------|------|---------------|
| `src/app.py` | 208 | メインエントリーポイント | Tk.Tk(), Frame, Label, ttk widgets, theme設定 |
| `src/gui/control_panel.py` | 314 | コントロールパネル | Frame, ttk.Button/Entry/Checkbutton/LabelFrame, Grid layout, after() polling |
| `src/gui/range_selector.py` | 106 | 範囲選択オーバーレイ | Toplevel, Canvas, fullscreen, alpha透過, crosshair描画 |
| `src/gui/export_dialog.py` | 51 | PDF出力オプション | Toplevel, filedialog, ttk.Scale/Checkbutton, modal wait |
| `src/gui/guards.py` | 26 | 権限チェック | messagebox.askyesno/showwarning |
| `src/gui/help.py` | 48 | ヘルプウィンドウ | Toplevel, Text widget (readonly) |
| `src/utils/status.py` | 100 | Toast・ログフィルタ | Toplevel (overrideredirect), Text tag管理 |

**合計**: ~850行の GUI コード

### Tkinter 依存機能の全容

#### ウィジェット
- **Basic**: `Tk`, `Frame`, `Label`, `Button`, `Entry`, `Checkbutton`, `Text`, `OptionMenu`
- **ttk**: `ttk.Frame`, `ttk.Label`, `ttk.Button`, `ttk.Entry`, `ttk.Checkbutton`, `ttk.LabelFrame`, `ttk.Scale`, `ttk.OptionMenu`
- **Container**: `Toplevel` (モーダル・非モーダル両用)
- **Graphics**: `Canvas` (矩形・線描画、座標管理)

#### 変数バインディング
- `StringVar`, `IntVar`, `DoubleVar`, `BooleanVar`
- Widget の `textvariable` / `variable` パラメータ

#### レイアウト
- `pack()` (主に縦並び、fill/expand)
- `grid()` (テーブル配置、sticky/padx/pady)
- `place()` (絶対配置、range_selectorで使用)

#### ダイアログ
- `tkinter.messagebox`: `showinfo`, `showwarning`, `showerror`, `askyesno`
- `tkinter.filedialog`: `asksaveasfilename`

#### ウィンドウ属性
- `-fullscreen`, `-alpha`, `-topmost`, `overrideredirect`
- `lift()`, `focus_set()`, `grab_set()`

#### タイマー・イベント
- `after(ms, callback)` - ポーリング、遅延実行
- `wait_window(toplevel)` - モーダル待機

#### スタイル・テーマ
- `ttk.Style` (theme_use, configure, map)
- `tk_setPalette` (classic Tk 色設定)

---

## PySide6 対応マッピング

### ウィジェット対応表

| Tkinter | PySide6 | 備考 |
|---------|---------|------|
| `Tk()` | `QApplication` + `QMainWindow` | App本体とメインウィンドウは分離 |
| `Frame` | `QWidget` / `QFrame` | QFrame は枠線付き |
| `Label` | `QLabel` | |
| `Button` | `QPushButton` | |
| `Entry` | `QLineEdit` | |
| `Checkbutton` | `QCheckBox` | |
| `Text` | `QTextEdit` / `QPlainTextEdit` | |
| `OptionMenu` | `QComboBox` | |
| `ttk.Scale` | `QSlider` | 値を IntVar → signal で取得 |
| `Canvas` | `QGraphicsView` or custom `paintEvent()` | range_selector は paintEvent が適切 |
| `Toplevel` | `QDialog` (modal) / `QWidget` (non-modal) | |
| `messagebox.*` | `QMessageBox` (static methods) | |
| `filedialog.*` | `QFileDialog` (static methods) | |

### 変数バインディング → Signal/Slot

Tkinter:
```python
self.count_var = tk.IntVar(value=10)
ttk.Entry(self, textvariable=self.count_var)
# read: self.count_var.get()
```

PySide6:
```python
self.count_edit = QLineEdit("10")
self.count_edit.textChanged.connect(self.on_count_changed)
# or direct read: int(self.count_edit.text())
```

**方針**: 双方向バインディングが必須でない限り、直接 `.text()` / `.isChecked()` で取得

### レイアウト対応表

| Tkinter | PySide6 | 備考 |
|---------|---------|------|
| `pack(side=LEFT)` | `QHBoxLayout` | |
| `pack(fill=BOTH, expand=True)` | `QVBoxLayout` + `addWidget(..., stretch)` | |
| `grid(row, column)` | `QGridLayout.addWidget(widget, row, col)` | |
| `place(x, y, relwidth, relheight)` | 絶対配置不要なら Layout、必要なら `setGeometry()` | |

### タイマー・イベント

| Tkinter | PySide6 | 備考 |
|---------|---------|------|
| `after(100, callback)` | `QTimer.singleShot(100, callback)` | |
| `after(100, self.poll)` (repeat) | `QTimer` + `timeout.connect(poll)` + `start(100)` | |
| `wait_window(dialog)` | `dialog.exec()` (blocking) | exec() は modal |

### ウィンドウ属性

| Tkinter | PySide6 | 備考 |
|---------|---------|------|
| `Toplevel(..., -fullscreen=True)` | `showFullScreen()` | |
| `-alpha=0.35` | `setWindowOpacity(0.35)` | |
| `-topmost=True` | `setWindowFlags(Qt.WindowStaysOnTopHint)` | |
| `overrideredirect(True)` | `setWindowFlags(Qt.FramelessWindowHint)` | |
| `lift()` | `raise_()` | |
| `grab_set()` | `setModal(True)` or `exec()` | |

---

## テスト戦略

### 基本方針

Qt GUI のテストは Tkinter 以上に環境依存性が高いため、以下の戦略で対応：

1. **ロジック層は GUI 非依存** - capture/, storage/, utils/ は既に GUI から独立しており、既存の単体テストをそのまま継続
2. **GUI層は smoke test + 結合テスト** - ウィジェット生成・基本動作のみテスト、細かい UI 操作は手動確認
3. **headless 実行** - CI 環境で Qt を offscreen モードで実行
4. **段階的テスト** - 各 Stage 完了時に該当コンポーネントのテストを追加

### テスト環境

#### 必要な依存

```
pytest>=7.0.0
pytest-qt>=4.2.0
PySide6>=6.5.0
```

#### headless 実行設定

**Linux/macOS CI 環境**:
```bash
export QT_QPA_PLATFORM=offscreen
pytest tests/qt/
```

**Windows**:
```bash
set QT_QPA_PLATFORM=offscreen
pytest tests/qt/
```

#### pytest-qt の役割

- `qtbot` fixture: ウィジェット生成・シグナル待機・イベント送信
- `qapp` fixture: QApplication の自動管理
- headless 環境での安定動作

### Stage 別テスト計画

#### Stage 1: Qt 基礎テスト

**テストファイル**: `tests/qt/test_app_qt.py`

**テスト項目**:
- [ ] QApplication が起動できる
- [ ] QMainWindow が生成できる
- [ ] ウィンドウサイズが設定される
- [ ] offscreen モードで動作する

**サンプル**:
```python
def test_app_window_creation(qtbot):
    from gui.app_qt import MainWindow
    window = MainWindow()
    qtbot.addWidget(window)
    assert window.windowTitle() == "Screenshot & PDF X"
    assert window.size().width() == 640
```

#### Stage 2: ControlPanel テスト

**テストファイル**: `tests/qt/test_control_panel_qt.py`

**テスト項目**:
- [ ] ControlPanel ウィジェット生成
- [ ] すべての入力フィールドが存在
- [ ] 設定の保存・読み込み
- [ ] ボタンクリックでシグナル発火

**サンプル**:
```python
def test_control_panel_widgets(qtbot, tmp_path):
    from gui.control_panel_qt import ControlPanel
    panel = ControlPanel(None, tmp_path, mock_rect_store)
    qtbot.addWidget(panel)
    assert panel.count_edit.text() == "10"
    panel.count_edit.setText("20")
    panel._persist_settings()
    # 再読み込み確認
    panel2 = ControlPanel(None, tmp_path, mock_rect_store)
    assert panel2.count_edit.text() == "20"
```

#### Stage 3: ダイアログテスト

**テストファイル**:
- `tests/qt/test_range_selector_qt.py`
- `tests/qt/test_dialogs_qt.py`

**テスト項目**:
- [ ] RangeSelector が fullscreen で表示される
- [ ] マウスドラッグで矩形が返却される
- [ ] Esc でキャンセル（None 返却）
- [ ] 論理座標と utils.scale の整合性
- [ ] export_dialog が QFileDialog を呼び出す
- [ ] QMessageBox が表示される（guards）

**サンプル**:
```python
def test_range_selector_cancel(qtbot, monkeypatch):
    from gui.range_selector_qt import select_range
    from PySide6.QtCore import Qt
    # Esc キー送信でキャンセル
    def simulate_escape():
        qtbot.keyPress(selector, Qt.Key_Escape)
    result = select_range(parent)
    assert result is None
```

#### Stage 4: ユーティリティテスト

**テストファイル**: `tests/qt/test_status_qt.py`

**テスト項目**:
- [ ] Toast が生成される
- [ ] level に応じた背景色
- [ ] 自動close（QTimer）
- [ ] ログビューアが表示される

#### Stage 5: 統合テスト

**既存 integration test の Qt 対応**:
- [ ] `tests/integration/test_two_page_run.py` を Qt 版で実行
- [ ] キャプチャ→PDF 出力の end-to-end 動作確認

### CI 設定

**GitHub Actions サンプル** (`.github/workflows/test.yml`):

```yaml
name: Test

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          sudo apt-get update
          sudo apt-get install -y libxkbcommon-x11-0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 libxcb-xinerama0 libxcb-xfixes0
          pip install -r requirements.txt

      - name: Run tests (headless)
        run: |
          export QT_QPA_PLATFORM=offscreen
          pytest tests/unit/
          pytest tests/qt/
          pytest tests/integration/
```

### テストカバレッジ目標

- **ロジック層**: 80%以上（既存レベル維持）
- **GUI層**: 50%以上（ウィジェット生成・基本操作のみ）
- **統合テスト**: 主要フロー（範囲選択→キャプチャ→PDF）をカバー

### テスト実行コマンド

```bash
# 全テスト
QT_QPA_PLATFORM=offscreen pytest

# Qt GUI テストのみ
QT_QPA_PLATFORM=offscreen pytest tests/qt/

# 統合テスト（時間がかかる）
QT_QPA_PLATFORM=offscreen pytest tests/integration/ -v
```

---

## 移行戦略: 5 Stage Approach

### Stage 1: Qt 基礎 + 最小 UI (新規作成)

**目的**: PySide6 動作確認、基本ウィンドウ起動、**座標系変換の基盤確立**

**成果物**:
- `src/app_qt.py` - QApplication + QMainWindow + 空のレイアウト
- **`src/utils/scale_qt.py` - Qt用スケール検出（重要：既存scale.pyとの互換性維持）**
- `requirements.txt` に以下を追加:
  - `PySide6>=6.5.0` (Qt6 ベース)
  - `pytest-qt>=4.2.0` (GUI テスト用)

**🚨 重要実装: 座標系変換の対応**
```python
# src/utils/scale_qt.py
from PySide6.QtWidgets import QWidget
from utils.scale import ScaleInfo

def detect_scale_qt(qwidget: QWidget) -> ScaleInfo:
    """Qt専用のスケール検出。Tkinter版のdetect_scale()と互換性維持"""
    ratio = qwidget.devicePixelRatio()
    return ScaleInfo(
        logical_to_physical=ratio,
        physical_to_logical=1.0/ratio
    )

# 使用例: RangeSelectorで
# self.scale_info = detect_scale_qt(self)
# physical_rect = logical_rect_to_physical(logical_rect, self.scale_info)
```

**検証**:
- `python src/app_qt.py` でウィンドウが開く
- **macOS Retina環境で`devicePixelRatio()`が2.0を返すことを確認**
- `QT_QPA_PLATFORM=offscreen pytest tests/qt/` でテストが実行できる

**想定行数**: ~80行（scale_qt.py含む）

---

### Stage 2: メインパネル移行 (control_panel)

**目的**: 最も複雑な UI コンポーネント (control_panel) を Qt に移植、**並行処理の問題解決**

**成果物**:
- `src/gui/control_panel_qt.py` - ControlPanel (QWidget)
  - すべての設定フィールド (QLineEdit, QCheckBox, QComboBox)
  - 4つのアクションボタン (QPushButton)
  - QGridLayout / QFormLayout でレイアウト
  - **Qt Signal/Slot による停止制御（QTimerではなく）**
- `src/app_qt.py` に control_panel_qt を統合
- **`src/utils/stop_flag_qt.py` - Qt Signal対応のStopFlag**

**移行詳細**:
```python
# Before (Tk)
self.count_var = tk.IntVar(value=10)
ttk.Entry(frame, textvariable=self.count_var)

# After (Qt)
self.count_edit = QLineEdit(str(self.settings.capture_count))
layout.addWidget(QLabel("キャプチャ枚数"), 0, 0)
layout.addWidget(self.count_edit, 0, 1)

# 取得時
count = int(self.count_edit.text())
```

**🚨 重要実装1: macOSでのマルチプロセシング対応**
```python
# src/app_qt.py の先頭に必須
import platform
import multiprocessing

if platform.system() == "Darwin":
    # macOSではspawn方式を強制（fork不可）
    multiprocessing.set_start_method('spawn', force=True)
```

**🚨 重要実装2: Qt Signal対応のStopFlag**
```python
# src/utils/stop_flag_qt.py
from PySide6.QtCore import QObject, Signal

class StopFlagQt(QObject):
    stopped = Signal()  # 停止シグナル

    def __init__(self):
        super().__init__()
        self._is_set = False

    def stop(self):
        self._is_set = True
        self.stopped.emit()  # 即座にシグナル発火

    def is_set(self):
        return self._is_set

# control_panel_qt.py での使用
class ControlPanel(QWidget):
    def __init__(self):
        self.stop_flag = StopFlagQt()
        self.stop_flag.stopped.connect(self.on_stopped)
        # QTimerの代わりにSignalで即座に停止

    def on_stopped(self):
        # キューポーリング停止、UI更新
        self.status_label.setText("Stopped")
```

**検証**:
- すべての設定が入力でき、保存・読み込みが動作する
- **サブプロセスキャプチャがmacOS/Windows/Linuxで正常動作**
- **緊急停止ボタンで0.5秒以内に停止（Tk版の100msポーリングより高速）**

**想定行数**: ~450行 (stop_flag_qt.py含む)

---

### Stage 3: ダイアログ群移行

#### 3-1: range_selector

**成果物**: `src/gui/range_selector_qt.py`

**技術選択**:
- Canvas → QWidget + `paintEvent()`
- 半透明フルスクリーン: `QWidget` + `setWindowOpacity()` + `showFullScreen()`
- 矩形描画: `QPainter` + `drawRect()`
- マウスイベント: `mousePressEvent`, `mouseMoveEvent`, `mouseReleaseEvent`

**サンプル**:
```python
class RangeSelector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowOpacity(0.35)
        self.showFullScreen()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 90))
        if self.drag_rect:
            painter.setPen(QPen(QColor(255, 68, 68), 3))
            painter.drawRect(self.drag_rect)

    def mousePressEvent(self, event):
        self.start_pos = event.pos()

    def mouseMoveEvent(self, event):
        self.drag_rect = QRect(self.start_pos, event.pos()).normalized()
        self.update()

    def mouseReleaseEvent(self, event):
        # 結果を保存して close
        self.result_rect = self.drag_rect
        self.close()

    def get_result(self):
        """論理座標を返す（重要：既存コードとの互換性維持）"""
        if not self.result_rect:
            return None
        # Qt座標は既に論理座標なのでそのまま返す
        return (
            self.result_rect.x(),
            self.result_rect.y(),
            self.result_rect.width(),
            self.result_rect.height()
        )

# 使用時の座標変換
from utils.scale_qt import detect_scale_qt
from utils.scale import logical_rect_to_physical

selector = RangeSelector()
logical_rect = selector.get_result()
if logical_rect:
    scale_info = detect_scale_qt(main_window)
    physical_rect = logical_rect_to_physical(logical_rect, scale_info)
    # physical_rectをmss/pyautoguiで使用
```

#### 3-2: export_dialog, guards, help

**成果物**:
- `src/gui/export_dialog_qt.py` - QFileDialog + QDialog (JPEG quality slider)
- `src/gui/guards_qt.py` - QMessageBox wrapper
- `src/gui/help_qt.py` - QDialog + QTextEdit (readonly)

**移行方針**:
- `messagebox.*` → `QMessageBox.information/warning/critical/question`
- `filedialog` → `QFileDialog.getSaveFileName`
- `Text(state="disabled")` → `QTextEdit.setReadOnly(True)`

---

### Stage 4: ユーティリティ移行

**成果物**: `src/utils/status_qt.py`

**Toast 実装**:
```python
class Toast(QWidget):
    def __init__(self, parent, message, level="info"):
        super().__init__(parent, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        layout = QVBoxLayout(self)
        label = QLabel(message)
        # level に応じた背景色
        colors = {"info": "#eef", "warning": "#ffe7b3", "error": "#ffcccc"}
        self.setStyleSheet(f"background-color: {colors[level]}; border: 1px solid black;")
        layout.addWidget(label)
        # 親の右下に配置
        self.move(parent.x() + parent.width() - 300, parent.y() + parent.height() - 80)
        self.show()
        QTimer.singleShot(2000, self.close)
```

**ログフィルタ**: Tk の Text tag → QTextEdit の `QTextCharFormat` + `setCharFormat()`

---

### Stage 5: 統合・切替・クリーンアップ

**タスク**:
1. すべての Qt ファイルを `src/app_qt.py` から起動して動作確認
2. Tkinter 版をバックアップ:
   - `src/app.py` → `src/app_tk_backup.py`
   - `src/gui/*.py` → `src/gui/*_tk_backup.py`
3. Qt 版をメインに:
   - `src/app_qt.py` → `src/app.py`
   - `src/gui/*_qt.py` → `src/gui/*.py`
4. `requirements.txt` から `ttkbootstrap` 削除 (不要になる)
5. 全機能の統合テスト (キャプチャ・PDF出力・範囲選択)

---

## リスク・懸念事項（対策済み）

### 1. ✅ **座標系の非互換性問題（対策済み）**

**リスク**: Tkinter/Qt/mssで座標系が異なり、Retinaディスプレイで破綻
**対策済み**:
- Stage 1で`scale_qt.py`を実装し、`devicePixelRatio()`で正確なスケール取得
- 既存の`logical_rect_to_physical()`関数をQt版でも再利用
- RangeSelectorは論理座標で統一し、使用時に物理座標に変換

### 2. Canvas → QPainter 移行の難易度

**リスク**: range_selector の Canvas (矩形・クロスヘア描画) が複雑
**対策**:
- Stage 3-1 で独立して実装・テスト
- 座標変換ロジックを明示的に実装

### 3. ✅ **サブプロセスキャプチャの競合問題（対策済み）**

**リスク**: multiprocessingがQt環境で正常動作しない可能性
**対策済み**:
- Stage 2で`multiprocessing.set_start_method('spawn')`を明示的に設定
- macOS/Windows/Linux各環境での動作確認を検証項目に追加

### 4. ✅ **停止応答性の問題（対策済み）**

**リスク**: Tk の `after()` ポーリング → Qt の QTimer でスレッドセーフティが変わる
**対策済み**:
- Stage 2で`StopFlagQt`をQt Signal対応に改良
- QTimerではなくSignal/Slotで即座に停止（0.5秒以内保証）
- worker thread → main thread の queue は既に実装済み

### 5. macOS 固有の属性

**リスク**: `-topmost` の挙動が異なる可能性
**対策**:
- Qt の `Qt.WindowStaysOnTopHint` でテスト
- range_selector で最前面表示を重点検証

### 6. テスト環境

**リスク**: GUI テストが headless で動かない
**対策**:
- 既存の Tk 版も GUI テストは限定的 (integration test のみ)
- Qt でも同様にロジックとUIを分離、ロジックのみ unit test

---

## ロールバック手順

**移行中に問題が発生した場合**:

1. **Stage 1-2**: Tk 版は無傷 → 単に Qt ファイル削除
2. **Stage 3-4**: Tk 版ファイルは `*_tk_backup.py` に退避 → リネームで復帰
3. **Stage 5 後**: git branch で `002-migration-qt` から main への merge を revert

**安全策**: 各 Stage 終了時に commit を作成し、問題があれば `git revert` 可能にする

---

## 期待される効果

### メリット

1. **モダンな UI フレームワーク**: Qt6 の豊富なウィジェット・テーマ
2. **クロスプラットフォーム統一**: Windows/macOS/Linux で一貫した見た目
3. **保守性向上**: Qt の Signal/Slot は Tk の Variable より明確
4. **将来の拡張性**: Qt Designer での UI 設計、QML への移行も視野

### デメリット (trade-off)

1. **依存追加**: `PySide6` は Tkinter (標準ライブラリ) より重い (~100MB)
2. **学習コスト**: Qt の API は Tk より複雑 (ただし一度覚えれば応用範囲広い)
3. **コード量増加**: Layout を明示するため、行数は 10-20% 増える可能性

---

## マイルストーン

| Stage | 成果物 | 検証項目 | 想定期間 |
|-------|--------|---------|---------|
| 1 | app_qt.py, requirements.txt | ウィンドウ起動 | 1日 |
| 2 | control_panel_qt.py | 設定入力・保存 | 2-3日 |
| 3 | range_selector_qt.py, dialogs | 範囲選択・ダイアログ動作 | 2-3日 |
| 4 | status_qt.py | Toast・ログビューア | 1日 |
| 5 | 統合・切替 | 全機能 end-to-end | 1-2日 |

**合計**: 7-10日 (実装者のQt習熟度次第)

---

## 次のステップ

1. `tasks.md` で各 Stage の詳細チェックリストを作成
2. Stage 1 開始: `src/app_qt.py` 作成
3. 各 Stage 終了時に git commit
4. Stage 5 完了後、PR レビュー → main merge
