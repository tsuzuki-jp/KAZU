# 数合わせ（Make Number Game）

提示された数字をそれぞれ1回ずつ使い、計算結果を目標値に合わせる tkinter 製ゲームです。
有理数は `fractions.Fraction` で誤差なく計算し、単純な平方根は `Root` として保持します。

## セットアップと起動

Ubuntu/Debian で tkinter または日本語フォントが未導入の場合は、先に次を実行してください。

```bash
sudo apt install python3-tk python3-venv fonts-noto-cjk
```

```bash
cd ~/games/KAZU
chmod +x setup.sh
./setup.sh
source venv/bin/activate
python main.py
```

`tkinter` はPython標準ライブラリですが、LinuxではOSパッケージが分割されている場合があります。そのため `pip` の `requirements.txt` には記載せず、必要に応じて `python3-tk` をOSのパッケージ管理機能で導入します。数式評価には外部パッケージ `simpleeval` を使用します。

日本語がすべて四角で表示される場合は日本語フォントがありません。`fonts-noto-cjk` などを導入してアプリを再起動してください。アプリは Noto Sans CJK、IPAゴシックなどの利用可能な日本語フォントを起動時に自動選択します。

## 遊び方

1. 要素数（2〜8）と目標値範囲を設定し、「新しいゲーム」を押します。
2. 緑色の「使える数字」と演算ボタンで式を作ります。
3. 「＝」を押すと、式で使った要素が計算結果1つに置き換わります。
4. 要素が最後の1つになったら「答え合わせ」を押します。

数字ボタンを連続して押して `1` と `2` を `12` にする操作はできません。同じ要素も1つの式で1回だけ使用できます。「一手戻る」は直前の計算前の要素と入力式を復元し、「リセット」は現在の問題の開始時点へ戻します。

`P`、`C`、`log` は左辺を入力してボタンを押し、右辺を入力して `)` で閉じます。たとえば `5 P 2` は画面上で `P(5, 2)`、`log₂8` は `log(2, 8)` の形になります。`√` と `!` は完成済みの式全体に適用できます。

## テスト

```bash
python -m unittest discover -s tests -v
```

数式は自由入力や組み込みの `eval()` を使わず、事前のAST検証と `simpleeval` の許可リストを組み合わせて計算します。
