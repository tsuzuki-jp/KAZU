#!/bin/bash
set -e

cd "$(dirname "$0")"

echo "Virtual Environmentのセットアップを開始します..."

if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo ""
    echo "エラー: tkinter が見つかりません。"
    echo "Ubuntu/Debianでは、次のコマンドでOSパッケージを導入してから再実行してください:"
    echo "sudo apt install python3-tk python3-venv"
    exit 1
fi

if command -v fc-list >/dev/null 2>&1 && ! fc-list :lang=ja | grep -q .; then
    echo ""
    echo "警告: 日本語フォントが見つかりません。文字が四角で表示される可能性があります。"
    echo "Ubuntu/Debianでは次のコマンドを実行してください:"
    echo "sudo apt install fonts-noto-cjk"
fi

python3 -m venv venv

source venv/bin/activate
echo "必要なパッケージをインストールしています..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo ""
echo "セットアップが完了しました！"
echo "仮想環境を有効にするには以下のコマンドを実行してください:"
echo "cd $(pwd)"
echo "source venv/bin/activate"
echo "ゲームの起動: python main.py"
