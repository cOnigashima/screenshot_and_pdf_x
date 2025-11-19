# Tkinter → PySide6 移行タスクリスト

**Branch**: `002-migration-qt` | **Updated**: 2025-11-19

---

## Stage 1: Qt 基礎 + 最小 UI

**目標**: PySide6 インストール、空ウィンドウ起動確認

### タスク

#### 1-1: 依存関係追加

- [ ] `requirements.txt` に以下を追加:
  - [ ] `PySide6>=6.5.0`
  - [ ] `pytest-qt>=4.2.0`

#### 1-2: 🚨 **座標系変換の基盤実装（必須）**

- [ ] `src/utils/scale_qt.py` を作成
  - [ ] `detect_scale_qt(qwidget: QWidget) -> ScaleInfo` 関数実装
  - [ ] `qwidget.devicePixelRatio()` でスケール取得
  - [ ] 既存の `ScaleInfo` データクラスを再利用
  - [ ] docstring で論理座標/物理座標の説明追加
- [ ] 動作確認:
  - [ ] `python -c "from utils.scale_qt import detect_scale_qt; print('OK')"` でインポート成功
  - [ ] macOS Retina環境で ratio=2.0 を確認（手動テスト）

#### 1-3: 最小 Qt アプリ作成

- [ ] `src/app_qt.py` を作成
  - [ ] QApplication + QMainWindow を初期化
  - [ ] ウィンドウタイトル "Screenshot & PDF X" 設定
  - [ ] ウィンドウサイズ 640x720 設定
  - [ ] 空の中央ウィジェット (QWidget) を配置
  - [ ] QVBoxLayout で基本レイアウト作成
- [ ] 動作確認: `python src/app_qt.py` でウィンドウが開く

#### 1-4: テスト環境構築

- [ ] `tests/qt/` ディレクトリを作成
- [ ] `tests/qt/__init__.py` を作成
- [ ] `tests/qt/conftest.py` を作成（共通 fixtures）
- [ ] `tests/qt/test_app_qt.py` を作成:
  - [ ] `test_qapplication_creation()` - QApplication 起動テスト
  - [ ] `test_main_window_creation(qtbot)` - MainWindow 生成テスト
  - [ ] `test_window_properties(qtbot)` - タイトル・サイズ確認
- [ ] `tests/qt/test_scale_qt.py` を作成:
  - [ ] `test_detect_scale_qt(qtbot)` - devicePixelRatio() 取得確認
  - [ ] `test_scale_info_compatibility()` - 既存ScaleInfoとの互換性
- [ ] headless 実行確認: `QT_QPA_PLATFORM=offscreen pytest tests/qt/`
- [ ] すべてのテストが PASS することを確認

#### 1-5: コミット

- [ ] git commit: "feat(qt): add minimal Qt window skeleton with tests"

**完了条件**: 空の Qt ウィンドウが表示され、閉じるボタンで終了できる

---

## Stage 2: メインパネル移行 (ControlPanel)

**目標**: コントロールパネルを Qt で再実装

### タスク

#### 2-1: 🚨 **multiprocessing対応（必須）**

- [ ] `src/app_qt.py` の先頭に以下を追加:
  ```python
  import platform
  import multiprocessing
  if platform.system() == "Darwin":
      multiprocessing.set_start_method('spawn', force=True)
  ```
- [ ] 動作確認: macOS環境で `python src/app_qt.py` がエラーなく起動

#### 2-2: 🚨 **StopFlag Signal化（必須）**

- [ ] `src/utils/stop_flag_qt.py` を作成
  - [ ] `StopFlagQt(QObject)` クラス定義
  - [ ] `stopped = Signal()` を定義
  - [ ] `stop()` メソッドで `stopped.emit()` を発火
  - [ ] `is_set()` メソッドで状態取得
  - [ ] 既存の `StopFlag` と同じインターフェース維持
- [ ] 動作確認: `python -c "from utils.stop_flag_qt import StopFlagQt; print('OK')"`

#### 2-3: ControlPanel クラス骨格

- [ ] `src/gui/control_panel_qt.py` を作成
- [ ] `ControlPanel(QWidget)` クラス定義
- [ ] `__init__` で project_dir, rect_store を受け取り
- [ ] Settings の読み込み (既存 `storage.settings` 使用)
- [ ] QVBoxLayout をメインレイアウトに設定
- [ ] **`self.stop_flag = StopFlagQt()` で初期化**

#### 2-4: アクションボタン (上段4つ)

- [ ] QHBoxLayout で横並び作成
- [ ] QPushButton x 4 作成:
  - [ ] "開始" → `on_start` に connect
  - [ ] "ドライラン" → `on_dry_run` に connect
  - [ ] "緊急停止" → `on_stop` に connect
  - [ ] "PDFとして保存" → `on_export` に connect
- [ ] ボタンを QHBoxLayout に追加
- [ ] メインレイアウトに追加

#### 2-5: キャプチャ設定 (QGroupBox)

- [ ] QGroupBox("キャプチャ設定") 作成
- [ ] QGridLayout でフィールド配置
- [ ] フィールド作成:
  - [ ] `count_edit` (QLineEdit) - キャプチャ枚数
  - [ ] `wait_edit` (QLineEdit) - 待機秒
  - [ ] `retry_edit` (QLineEdit) - リトライ回数
  - [ ] `timeout_edit` (QLineEdit) - Timeout秒
- [ ] ラベル (QLabel) を各フィールドの左に配置
- [ ] 説明ラベル "Timeout超過で停止。推奨1-2秒" 追加
- [ ] 初期値をsettingsから読み込んで設定

#### 2-6: ページ送り設定 (QGroupBox)

- [ ] QGroupBox("ページ送り") 作成
- [ ] QVBoxLayout 作成
- [ ] ラジオボタン:
  - [ ] `radio_key` (QRadioButton) - "キー"
  - [ ] `radio_click` (QRadioButton) - "クリック右中央"
  - [ ] QButtonGroup でグループ化
- [ ] `page_key_combo` (QComboBox) - right/pagedown 選択
- [ ] QHBoxLayout でラジオ+コンボを配置
- [ ] 初期値を settings から設定

#### 2-7: クリック設定 (QGroupBox)

- [ ] QGroupBox("クリック設定") 作成
- [ ] QVBoxLayout 作成
- [ ] `focus_restore_check` (QCheckBox) - "フォーカスを戻す"
- [ ] クリック座標 (論理):
  - [ ] `click_x_edit` (QLineEdit)
  - [ ] `click_y_edit` (QLineEdit)
  - [ ] QHBoxLayout で横並び + ラベル
- [ ] 初期値を settings から設定

#### 2-8: オプション (QGroupBox)

- [ ] QGroupBox("オプション") 作成
- [ ] `subprocess_check` (QCheckBox) - "サブプロセスキャプチャ"
- [ ] 初期値を settings から設定

#### 2-9: ステータス・ログボタン

- [ ] `status_label` (QLabel) - "Status: idle"
- [ ] QPushButton("ログを表示") → `on_show_log` に connect

#### 2-10: 🚨 **ハンドラ実装（Signal対応）**

- [ ] `_persist_settings()` - 全フィールドから Settings を作成・保存
- [ ] `on_dry_run()` - 既存ロジック維持、messagebox → QMessageBox
- [ ] `on_start()` - 既存ロジック維持、**QTimerは使わない**
- [ ] `on_stop()` - **`stop_flag.stop()` でSignal発火 + ステータス更新**
- [ ] `on_stopped()` - **Signal受信ハンドラ、キューポーリング停止**
- [ ] `on_export()` - filedialog → QFileDialog, messagebox → QMessageBox
- [ ] `poll_queue()` - **QTimerで100ms間隔、stop_flag.stopped connectで即座停止**
- [ ] `on_show_log()` - Stage 4 まで仮実装 (placeholder QMessageBox)

#### 2-11: app_qt.py への統合

- [ ] `src/app_qt.py` で ControlPanel_qt をインポート
- [ ] RectStore, project_dir を準備
- [ ] 範囲選択ボタン (仮: QPushButton、Stage 3 で本実装)
- [ ] ControlPanel を QVBoxLayout に追加
- [ ] 動作確認: ボタン配置、設定入力、保存が動く

#### 2-12: テスト作成

- [ ] `tests/qt/test_control_panel_qt.py` を作成:
  - [ ] `test_control_panel_creation(qtbot, tmp_path)` - ウィジェット生成
  - [ ] `test_all_widgets_exist(qtbot, tmp_path)` - すべてのフィールド存在確認
  - [ ] `test_settings_load(qtbot, tmp_path)` - 設定読み込みテスト
  - [ ] `test_settings_save(qtbot, tmp_path)` - 設定保存テスト
  - [ ] `test_button_signals(qtbot, tmp_path)` - ボタンクリックシグナル確認
  - [ ] `test_persist_settings(qtbot, tmp_path)` - _persist_settings() 動作確認
  - [ ] **`test_stop_signal(qtbot, tmp_path)` - StopFlagQt Signal発火確認**
- [ ] `tests/qt/test_stop_flag_qt.py` を作成:
  - [ ] `test_stop_flag_qt_signal(qtbot)` - stopped Signal発火テスト
  - [ ] `test_stop_flag_qt_is_set()` - is_set() 動作確認
- [ ] headless 実行確認: `QT_QPA_PLATFORM=offscreen pytest tests/qt/test_control_panel_qt.py tests/qt/test_stop_flag_qt.py`
- [ ] すべてのテストが PASS することを確認

#### 2-13: 手動動作確認・コミット

- [ ] `python src/app_qt.py` で起動し、手動確認:
  - [ ] すべてのフィールドに値を入力して保存確認
  - [ ] ドライランボタンでダイアログ表示確認 (範囲未設定警告)
  - [ ] **サブプロセスキャプチャチェックボックスのON/OFF動作確認**
  - [ ] **緊急停止ボタンの応答性確認（0.5秒以内に停止）**
- [ ] git commit: "feat(qt): migrate ControlPanel to Qt with Signal-based stop control"

**完了条件**:
- コントロールパネルのすべての UI 要素が表示され、設定の読み書きが動作
- **サブプロセスキャプチャがmacOS/Windows/Linuxで動作**
- **緊急停止ボタンが即座に反応（QTimerポーリングより高速）**

---

## Stage 3: ダイアログ群移行

### Stage 3-1: range_selector

**目標**: フルスクリーン半透明オーバーレイで範囲ドラッグ選択

#### タスク

- [ ] `src/gui/range_selector_qt.py` を作成
- [ ] `RangeSelector(QWidget)` クラス定義
- [ ] ウィンドウフラグ設定:
  - [ ] `Qt.WindowStaysOnTopHint`
  - [ ] `Qt.FramelessWindowHint`
- [ ] `setWindowOpacity(0.35)` で半透明化
- [ ] `showFullScreen()` でフルスクリーン表示
- [ ] 背景を黒塗り (`paintEvent` で `fillRect`)
- [ ] マウスイベント実装:
  - [ ] `mousePressEvent` - ドラッグ開始位置を記録
  - [ ] `mouseMoveEvent` - 矩形を更新、`update()` で再描画
  - [ ] `mouseReleaseEvent` - 矩形確定、ウィンドウを閉じる
  - [ ] `keyPressEvent` - Esc でキャンセル
- [ ] `paintEvent` で矩形描画:
  - [ ] QPainter で赤枠 (3px, #ff4444) 描画
  - [ ] クロスヘア (破線) 描画
  - [ ] 説明テキスト描画 (左上)
- [ ] 🚨 **結果取得メソッド（座標系対応）**:
  - [ ] `get_result()` - 選択された矩形 (x, y, w, h) を**論理座標**で返す
  - [ ] キャンセル時は None
  - [ ] docstringで「論理座標を返す」ことを明記
- [ ] 🚨 **座標系変換の確認**:
  - [ ] `detect_scale_qt()` を使用して ScaleInfo を取得
  - [ ] `logical_rect_to_physical()` でキャプチャ座標に変換
  - [ ] Retina環境で論理座標と物理座標が2倍の関係にあることを確認
- [ ] 動作確認:
  - [ ] `python -c "from gui.range_selector_qt import test; test()"` でテスト
  - [ ] ドラッグで赤枠表示、Esc でキャンセル確認
- [ ] `src/app_qt.py` の範囲選択ボタンから呼び出し
- [ ] git commit: "feat(qt): add range selector overlay"

**完了条件**: フルスクリーンオーバーレイでドラッグ選択、矩形取得が動作

---

### Stage 3-2: export_dialog

**目標**: PDF保存ダイアログ + JPEG品質選択

#### タスク

- [ ] `src/gui/export_dialog_qt.py` を作成
- [ ] `ask_export_options(parent, initialdir)` 関数定義
- [ ] QFileDialog.getSaveFileName() で保存パス選択
- [ ] QDialog でオプション選択ダイアログ作成:
  - [ ] QCheckBox("省サイズモード(JPEG変換)")
  - [ ] QSlider (50-100) - JPEG品質
  - [ ] QLabel で品質数値表示
  - [ ] OK/Cancel ボタン
- [ ] exec() でモーダル待機
- [ ] 戻り値: (Path, quality or None)
- [ ] control_panel_qt.py の `on_export` から呼び出し
- [ ] git commit: "feat(qt): add export dialog"

**完了条件**: PDF保存パス選択 + 品質オプションが動作

---

### Stage 3-3: guards

**目標**: 権限チェックダイアログ

#### タスク

- [ ] `src/gui/guards_qt.py` を作成
- [ ] `ensure_ready(range_set: bool)` 関数定義
- [ ] QMessageBox.question() で権限確認
- [ ] QMessageBox.warning() で範囲未設定警告
- [ ] 既存 utils.permissions と統合
- [ ] control_panel_qt.py から呼び出し確認
- [ ] git commit: "feat(qt): add permission guards"

**完了条件**: 権限・範囲チェックダイアログが表示される

---

### Stage 3-4: help

**目標**: ヘルプウィンドウ

#### タスク

- [ ] `src/gui/help_qt.py` を作成
- [ ] `show_help(parent)` 関数定義
- [ ] QDialog + QTextEdit (readonly) でヘルプ表示
- [ ] HELP_TEXT (既存) を表示
- [ ] 閉じるボタン追加
- [ ] app_qt.py にヘルプボタン追加 (メニューまたはボタン)
- [ ] git commit: "feat(qt): add help dialog"

**完了条件**: ヘルプテキストが読み取り専用ダイアログで表示

---

### Stage 3-5: ダイアログテスト統合

**目標**: Stage 3 で作成したすべてのダイアログのテスト

#### タスク

- [ ] `tests/qt/test_range_selector_qt.py` を作成:
  - [ ] `test_range_selector_creation(qtbot)` - ウィジェット生成
  - [ ] `test_fullscreen_display(qtbot)` - フルスクリーン表示確認
  - [ ] `test_escape_cancel(qtbot)` - Esc でキャンセル
  - [ ] `test_coordinate_system(qtbot)` - 論理座標返却確認
  - [ ] `test_scale_consistency(qtbot)` - utils.scale との整合性
- [ ] `tests/qt/test_dialogs_qt.py` を作成:
  - [ ] `test_export_dialog_creation(qtbot, monkeypatch)` - export_dialog 生成
  - [ ] `test_guards_ready_check(monkeypatch)` - ensure_ready() 動作確認
  - [ ] `test_help_dialog_display(qtbot)` - ヘルプウィンドウ表示
- [ ] headless 実行確認: `QT_QPA_PLATFORM=offscreen pytest tests/qt/test_range_selector_qt.py tests/qt/test_dialogs_qt.py`
- [ ] すべてのテストが PASS することを確認
- [ ] git commit: "test(qt): add dialog tests"

**完了条件**: すべてのダイアログテストが headless で実行できる

---

## Stage 4: ユーティリティ移行 (status_qt)

**目標**: Toast通知・ログビューアを Qt で実装

### タスク

#### 4-1: Toast 通知

- [ ] `src/utils/status_qt.py` を作成
- [ ] `toast(parent, message, duration_ms, level)` 関数定義
- [ ] Toast(QWidget) クラス:
  - [ ] FramelessWindowHint, WindowStaysOnTopHint
  - [ ] 背景色を level (info/warning/error) で変更
  - [ ] QLabel でメッセージ表示
  - [ ] 親ウィンドウの右下に配置 (`move()`)
  - [ ] QTimer.singleShot() で自動close
- [ ] control_panel_qt.py から呼び出し確認
- [ ] git commit: "feat(qt): add toast notification"

#### 4-2: ログビューア (仮実装)

- [ ] `on_show_log()` でログファイル読み込み
- [ ] QDialog + QTextEdit でログ表示
- [ ] フィルタ機能:
  - [ ] QLineEdit (検索ワード)
  - [ ] QCheckBox (Regex)
  - [ ] QComboBox (Level: ALL/INFO/WARNING/ERROR)
  - [ ] QPushButton("適用") → フィルタ再適用
  - [ ] QCheckBox("自動追従") → QTimer で定期更新
- [ ] `filter_and_color_log()` を Qt 向けに調整:
  - [ ] Text tag → QTextCharFormat + setCharFormat()
  - [ ] ERROR: red, WARNING: orange, FILT: yellow background
- [ ] 更新・閉じるボタン追加
- [ ] git commit: "feat(qt): add log viewer with filters"

#### 4-3: ユーティリティテスト

- [ ] `tests/qt/test_status_qt.py` を作成:
  - [ ] `test_toast_creation(qtbot)` - Toast ウィジェット生成
  - [ ] `test_toast_levels(qtbot)` - level に応じた背景色確認
  - [ ] `test_toast_auto_close(qtbot)` - QTimer による自動close
  - [ ] `test_log_viewer_display(qtbot, tmp_path)` - ログビューア表示
  - [ ] `test_log_filter(qtbot, tmp_path)` - フィルタ機能動作確認
- [ ] headless 実行確認: `QT_QPA_PLATFORM=offscreen pytest tests/qt/test_status_qt.py`
- [ ] すべてのテストが PASS することを確認
- [ ] git commit: "test(qt): add status utility tests"

**完了条件**: Toast通知が表示され、ログビューアでフィルタ・色分けが動作

---

## Stage 5: 統合・切替・クリーンアップ

**目標**: Qt版を正式版に昇格、Tk版を退避

### タスク

#### 5-1: 手動統合テスト

- [ ] `python src/app_qt.py` で起動
- [ ] 全機能を手動テスト:
  - [ ] 範囲選択 → ドライラン → キャプチャ開始 → 停止
  - [ ] 設定保存・読み込み
  - [ ] PDF出力 (JPEG品質選択)
  - [ ] ログビューア (フィルタ・レベル)
  - [ ] Toast通知 (各種level)
  - [ ] 権限チェックダイアログ
  - [ ] ヘルプ表示
- [ ] macOS で -topmost, フルスクリーン動作確認
- [ ] バグ修正 & 再テスト

#### 5-2: 統合テスト自動化

- [ ] 既存の integration test を Qt 版で実行:
  - [ ] `tests/integration/test_two_page_run.py` を確認
  - [ ] Qt 版でも動作するか検証（GUI非依存部分）
- [ ] 必要に応じて integration test を修正
- [ ] headless 実行確認: `QT_QPA_PLATFORM=offscreen pytest tests/integration/`
- [ ] すべての integration test が PASS することを確認

#### 5-3: CI 設定追加

- [ ] `.github/workflows/test.yml` を作成または更新:
  - [ ] Ubuntu 環境で Qt 依存ライブラリをインストール
  - [ ] QT_QPA_PLATFORM=offscreen で pytest 実行
  - [ ] tests/unit/, tests/qt/, tests/integration/ をすべて実行
- [ ] CI が green であることを確認
- [ ] git commit: "ci: add Qt test workflow"

#### 5-4: Tk版バックアップ

- [ ] `src/app.py` → `src/app_tk_backup.py` にコピー
- [ ] `src/gui/control_panel.py` → `src/gui/control_panel_tk_backup.py`
- [ ] `src/gui/range_selector.py` → `src/gui/range_selector_tk_backup.py`
- [ ] `src/gui/export_dialog.py` → `src/gui/export_dialog_tk_backup.py`
- [ ] `src/gui/guards.py` → `src/gui/guards_tk_backup.py`
- [ ] `src/gui/help.py` → `src/gui/help_tk_backup.py`
- [ ] `src/utils/status.py` → `src/utils/status_tk_backup.py`
- [ ] git commit: "chore: backup Tk version before Qt migration"

#### 5-5: Qt版を正式版に昇格

- [ ] `src/app_qt.py` → `src/app.py` で上書き
- [ ] `src/gui/control_panel_qt.py` → `src/gui/control_panel.py`
- [ ] `src/gui/range_selector_qt.py` → `src/gui/range_selector.py`
- [ ] `src/gui/export_dialog_qt.py` → `src/gui/export_dialog.py`
- [ ] `src/gui/guards_qt.py` → `src/gui/guards.py`
- [ ] `src/gui/help_qt.py` → `src/gui/help.py`
- [ ] `src/utils/status_qt.py` → `src/utils/status.py`
- [ ] git commit: "feat(qt): replace Tk with Qt as main GUI"

#### 5-6: requirements.txt 更新

- [ ] `ttkbootstrap` を削除 (不要)
- [ ] `PySide6` が存在することを確認
- [ ] git commit: "chore: remove ttkbootstrap from requirements"

#### 5-7: 最終動作確認

- [ ] `python src/app.py` で起動 (Qt版が起動)
- [ ] 全機能の end-to-end テスト (再実施)
- [ ] エラーログ確認 (app_ui.log)
- [ ] README.md 更新 (任意):
  - [ ] "Tkinter → PySide6 に移行" を記載
  - [ ] 依存関係更新を明記

#### 5-8: PR作成・レビュー

- [ ] Branch `002-migration-qt` を push
- [ ] Pull Request 作成:
  - [ ] タイトル: "feat: migrate GUI from Tkinter to PySide6"
  - [ ] 本文: plan.md の概要を引用
  - [ ] チェックリスト: このtasks.md のリンク
- [ ] レビュー対応
- [ ] main へ merge

**完了条件**: Qt版がメイン、Tk版はバックアップとして保存、全機能が動作

---

## トラブルシューティング

### よくある問題

#### 0. 🚨 座標系の不整合（最重要）

**症状**: Retinaディスプレイでキャプチャ範囲がずれる、真っ黒な画像が取得される
**原因**: 論理座標と物理座標の変換ミス
**対策**:
- `detect_scale_qt(qwidget)` で正確なスケールを取得
- RangeSelectorの`get_result()`が**論理座標**を返すことを確認
- キャプチャ時に`logical_rect_to_physical()`で物理座標に変換
- デバッグログで論理座標と物理座標を両方出力して確認

```python
# 正しい使い方
logical_rect = range_selector.get_result()
scale_info = detect_scale_qt(main_window)
physical_rect = logical_rect_to_physical(logical_rect, scale_info)
# physical_rectをmss.grab()に渡す
```

#### 1. PySide6 インストールエラー

**症状**: `pip install PySide6` が失敗
**対策**:
- Python 3.8+ を使用しているか確認
- `pip install --upgrade pip` で pip を更新
- M1/M2 Mac の場合: `arch -arm64 pip install PySide6`

#### 2. 🚨 サブプロセスキャプチャがフリーズ

**症状**: サブプロセスキャプチャを有効にするとアプリが応答しなくなる
**原因**: macOSでmultiprocessingのfork方式がQt環境で禁止されている
**対策**:
- `app_qt.py`の**先頭**に以下を追加（QApplication初期化より前）:
```python
import platform
import multiprocessing
if platform.system() == "Darwin":
    multiprocessing.set_start_method('spawn', force=True)
```
- エラーログで "fork" または "multiprocessing" を検索

#### 3. QTimer でキャプチャが動かない / 停止ボタンが効かない

**症状**: `poll_queue()` が呼ばれない、または緊急停止ボタンを押しても止まらない
**対策**:
- `QTimer.singleShot()` は1回限り → 繰り返しは `QTimer()` + `start(interval)` + `timeout.connect()`
- `self.timer` をインスタンス変数として保持 (GC されないように)
- **StopFlagQt.stopped Signal を使う** → `stop_flag.stopped.connect(self.on_stopped)` で即座に停止
- ポーリング間隔は 100ms 以下を推奨（応答性確保）

#### 4. range_selector で矩形が描画されない

**症状**: paintEvent が呼ばれているが矩形が見えない
**対策**:
- `self.update()` を mouseMoveEvent で呼んでいるか確認
- QPainter の pen/brush が正しく設定されているか確認
- 座標が画面外に飛んでいないか確認 (`normalized()` 使用)

#### 5. Toast が表示されない

**症状**: `toast()` 呼び出し後に何も表示されない
**対策**:
- Toast ウィジェットが GC されていないか → 親を設定、または `self.toast` で保持
- `show()` を呼んでいるか確認
- 座標が画面外に飛んでいないか確認

#### 6. macOS で -topmost が効かない

**症状**: Qt.WindowStaysOnTopHint を設定しても最前面に来ない
**対策**:
- `raise_()` と `activateWindow()` を併用
- `setWindowFlags()` の後に `show()` を再実行

---

## 進捗追跡

### Stage別完了状況

- [ ] Stage 1: Qt 基礎 + テスト (4 subsections)
- [ ] Stage 2: ControlPanel + テスト (11 subsections)
- [ ] Stage 3: ダイアログ群 + テスト (5 subsections: 3-1, 3-2, 3-3, 3-4, 3-5)
- [ ] Stage 4: ユーティリティ + テスト (3 subsections)
- [ ] Stage 5: 統合・切替・CI (8 subsections)

### 全体進捗

**完了タスク**: 0 / ~100
**進捗率**: 0%

**注**: テスト追加により総タスク数が増加しました。各Stageのテストタスクは該当Stageの最後に配置されています。

---

## 次のアクション

1. Stage 1 の最初のタスクから開始: `requirements.txt` に `PySide6` 追加
2. 各タスク完了時にこのファイルのチェックボックスを更新
3. 各 Stage 完了時に git commit
4. 問題が発生したらトラブルシューティングセクションを参照
