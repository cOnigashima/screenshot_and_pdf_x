# QA Checklist: GUI Auto Page Capture & PDF Export

**Created**: 2025-11-17
**Feature**: specs/001-gui-auto-capture/spec.md

## Pre-flight & Permissions
- [ ] macOS 権限が許可済み: Screen Recording + Accessibility（未許可なら System Settings を開く導線が動作する）
- [ ] Dry-run 成功し、プレビューが正しく表示される（黒画面時は警告が出る）
- [ ] 座標系ドキュメント(`docs/coords.md`)を参照し、論理/物理変換が設定通りに機能する

## Capture Flow (US1/US2)
- [ ] 範囲指定ドラッグが論理座標で保存され、物理座標に変換される
- [ ] 自動キャプチャは GUI から開始でき、Stop を押すと0.5秒以内に停止する
- [ ] 進捗ラベルが `Capturing… (X done)` で更新され、完了/エラーで反映される
- [ ] デフォルト右中央クリック／任意座標クリックが正しくページ送りする（フォーカス復帰オプションON/OFF両方）
- [ ] 重複/黒フレームヒューリスティックが発火した場合、エラー/リトライ導線が表示される
- [ ] 重複/黒フレーム判定は「同一セッション内」でのみ判定され、別セッションではリセットされること

## File Outputs & Naming
- [ ] キャプチャPNGが `page_%04d.png` で欠番なく保存される
- [ ] Tempプロジェクト配下にログファイルが生成され、主要イベントが記録される
- [ ] 緊急停止後に以降のファイルが書き込まれていないことを確認

## PDF Export (US3)
- [ ] PDF保存ダイアログが起動し、ページ順が昇順で正しい
- [ ] 省サイズモード(JPEG)のON/OFFでPDFサイズが変化する
- [ ] 50枚PNG→PDF が 10s以内（目標、仕様は60s以内）で完了する

## Error Handling & UX
- [ ] 権限不足時にエラーメッセージ＋System Settings誘導を提示し、本番開始がブロックされる
- [ ] フォーカスがリーダーにない場合でも安全クリックでフォーカスが戻ることを確認
- [ ] ディスク不足など致命エラー時、ユーザーにエラー内容が表示されログに残る

## Tests & CI (manual dev check)
- [ ] `pytest tests/unit/test_naming.py` が通る
- [ ] `pytest tests/unit/test_capture_state.py` が通る
- [ ] `pytest tests/integration/test_stop_latency.py` が通る
- [ ] `pytest tests/integration/test_pdf_perf.py` が通る
- [ ] (任意) 追加のGUI smokeテストを実行
