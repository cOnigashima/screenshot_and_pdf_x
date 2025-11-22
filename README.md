# Screenshot & PDF X

GUI自動ページキャプチャアプリ

## セットアップ

### 1. 依存関係のインストール

```bash
pip install -r requirements.txt
```

### 2. アプリの起動

```bash
python src/app.py
```

## 必要な権限（macOS）

- **Screen Recording**: システム環境設定 > セキュリティとプライバシー > 画面収録
- **Accessibility**: システム環境設定 > セキュリティとプライバシー > アクセシビリティ

## 使い方

1. **キャプチャ範囲を指定**: ボタンをクリックして画面上で範囲をドラッグ選択
2. **ドライラン**: 範囲が正しく設定されているかテスト
3. **キャプチャ開始**: 指定した枚数のスクリーンショットを自動撮影
4. **PDF出力**: キャプチャした画像をPDFにエクスポート

## テスト実行

```bash
export QT_QPA_PLATFORM=offscreen
python3 -m pytest tests/qt/ -v
```

## トラブルシューティング

### モジュールが見つからない

```bash
pip install -r requirements.txt
```

### 画面収録権限エラー

システム環境設定でScreen Recording権限を付与してください。

### ログの確認

ログは `_tmp_project/logs/app.log` に保存されます。

```bash
cat _tmp_project/logs/app.log
```
