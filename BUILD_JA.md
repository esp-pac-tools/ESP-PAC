# ESP PACMAN / PACBURN 1.0.0 の開発環境を作る

Windows 上で VS Code と PowerShell を使用し、ESP PACMAN（パッケージ作成）と ESP PACBURN（書き込み）の開発環境を構築する手順です。

Python の仮想環境（venv）を利用することで、ほかのプロジェクトのライブラリやバージョンに影響されにくくなります。ESP PACMAN と ESP PACBURN は一つの仮想環境を共有します。

## 1. 開発に必要なもの

- Windows 64ビット
- CPython 3.15.2（Windows x64）：この版のビルド環境に合わせる
- Visual Studio Code（VS Code）と Microsoft の Python 拡張機能
- ESP PAC 1.0.0 のソースコード一式
- インターネット接続（Python ライブラリのインストール時）

以下のコマンドは PowerShell で実行します。Python がインストールされていることを確認してください。

```powershell
python --version
python -c "import struct; print(struct.calcsize('P') * 8)"
```

想定する表示は次のとおりです。

```text
Python 3.15.2
64
```

異なる Python が選ばれている場合は、先に使用する Python を確認します。別の仮想環境を使用中の場合は、その環境で `deactivate` を実行して終了してから作業します。

## 2. 作業フォルダーとソースコードを準備する

任意の場所に新しい作業フォルダーを作成します。ここでは F ドライブの既存の OpenSourceProject フォルダーの下に pacman_tools を作る例を示します。自分のPCに合わせてパスを変更してください。

```powershell
New-Item -ItemType Directory -Path "F:\OpenSourceProject\pacman_tools" -Force
Set-Location "F:\OpenSourceProject\pacman_tools"
```

ダウンロードしたソースコードの ZIP ファイルをエクスプローラーで展開し、ESP_PAC_1.0.0 フォルダーを pacman_tools の直下に配置します。

PowerShell で展開する場合の例：

```powershell
Expand-Archive -LiteralPath "$HOME\Downloads\ESP_PAC_1.0.0_Source.zip" -DestinationPath .
```

ZIP ファイル名は例です。実際に入手したファイル名に置き換えてください。ZIP の内部構成によっては、展開後に ESP_PAC_1.0.0 フォルダーを移動する必要があります。

この段階のフォルダー構成は以下のとおりです（主なファイルのみ）。

```text
pacman_tools/
└── ESP_PAC_1.0.0/
    ├── ESP_PACMAN/
    ├── ESP_PACBURN/
    ├── THIRD_PARTY_NOTICES/
    ├── LICENSE
    ├── COPYRIGHT.md
    ├── README.md
    ├── BUILD.md
    ├── requirements-build.txt
    └── requirements-evaluated.txt
```

VS Code で pacman_tools フォルダーを開き、ターミナルを起動します。

## 3. 仮想環境を作成する

現在のフォルダーが pacman_tools であることを確認して、次のコマンドを実行します。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

仮想環境が有効になると、PowerShell のプロンプトの先頭に通常 `(.venv)` が表示されます。

```text
(.venv) PS F:\OpenSourceProject\pacman_tools>
```

フォルダー構成は次のようになります。

```text
pacman_tools/
├── .venv/
└── ESP_PAC_1.0.0/
    ├── ESP_PACMAN/
    ├── ESP_PACBURN/
    ├── requirements-build.txt
    └── requirements-evaluated.txt
```

※ 別の場所で作成した .venv をコピーして使用しないでください。仮想環境内には作成時のパスを参照するファイルが存在するため、新しい場所で正しく動作しない場合があります。

### VS Code の Python を設定する

1. Ctrl + Shift + P でコマンドパレットを開く。
2. `Python: Select Interpreter` を選択する。
3. 作成した `.venv\Scripts\python.exe` を選択する。
4. 必要に応じてターミナルを開き直す。

使用中の Python と pip の実体を確認します。

```powershell
python -c "import sys; print(sys.executable)"
python -m pip --version
```

両方とも今回作成した pacman_tools\.venv の下を参照していれば、正しい環境です。

PowerShell の実行ポリシーにより Activate.ps1 が実行できない場合も、仮想環境の Python を直接指定して利用できます。例えば pacman_tools にいる状態で、

```powershell
.\.venv\Scripts\python.exe --version
```

のように実行します。その場合、以降の Python コマンドもこの仮想環境の python.exe の絶対パスを指定して実行してください。

## 4. 必要なライブラリをインストールする

### pip の確認

```powershell
python -m pip --version
```

必要な場合に限り、pip を更新します。評価済みの環境をできるだけ再現するため、更新は必須ではありません。

```powershell
python -m pip install --upgrade pip
```

### ビルド用ライブラリのインストール

ソースコードのフォルダーへ移動します。

```powershell
cd ESP_PAC_1.0.0
```

必要なライブラリをまとめてインストールします。

```powershell
python -m pip install -r requirements-build.txt
```

`-r` は、テキストファイルに記述されたパッケージを読み込む指定です。省略すると、pip は requirements-build.txt という名前のパッケージを探してしまいます。

このプロジェクトでは、次の2つのファイルを使用しています。

| ファイル | 役割 |
| --- | --- |
| requirements-build.txt | 開発・EXE作成に必要なライブラリとバージョンの指定 |
| requirements-evaluated.txt | 評価済み開発環境のバージョン記録。上のファイルから `-c` で参照し、依存ライブラリのバージョンの制約に使用 |

両方を同じフォルダーに置きます。requirements-evaluated.txt に記録されている全ライブラリがインストールされるわけではありません。

なお、`pip install` ではなく `python -m pip install` と記述することで、現在選択している Python に対応した pip を使用できます。

## 5. 開発環境を確認する

```powershell
python -m pip check
python -m pip freeze
```

pip check で依存関係の問題がないことを確認します。

主なライブラリのバージョンは次のとおりです。

| ライブラリ | バージョン |
| --- | --- |
| esptool | 5.7.0 |
| PyInstaller | 6.22.3 |
| pyinstaller-hooks-contrib | 2026.10 |
| cryptography | 51.0.1 |
| pyserial | 3.5 |

必要に応じて、今回実際にインストールしたバージョンを別ファイルに保存しておくと便利です。

```powershell
python -m pip freeze > requirements-actual.txt
```

配布されている requirements-build.txt や requirements-evaluated.txt は上書きしないでください。

GUI に必要な Tkinter の動作確認もできます。

```powershell
python -m tkinter
```

確認用ウィンドウが表示されたら閉じます。

以上で、ESP PACMAN / PACBURN の開発・ビルド用仮想環境の準備が完了します。

## 6. ソースコードを実行し、EXEを作成する

現在のフォルダーは ESP_PAC_1.0.0 です。付属の BUILD.md も参照してください。

### ESP PACMAN

```powershell
cd ESP_PACMAN
python -m unittest discover -v
python esp_pacman.py
```

テスト結果とGUIの起動を確認したら、アプリを終了してから EXE を作成します。

```powershell
python -m PyInstaller --clean --noconfirm esp_pacman.spec
New-Item -ItemType Directory -Path .\dist\languages -Force | Out-Null
Copy-Item -Path .\languages\* -Destination .\dist\languages -Recurse -Force
.\dist\esp_pacman.exe
```

動作確認後、アプリを終了します。

### ESP PACBURN

```powershell
cd ..\ESP_PACBURN
python -m unittest discover -v
python esp_pacburn_modular.py
```

テスト結果とGUIの起動を確認したら、アプリを終了してから EXE を作成します。

```powershell
python -m PyInstaller --clean --noconfirm esp_pacburn_modular.spec
New-Item -ItemType Directory -Path .\dist\languages -Force | Out-Null
Copy-Item -Path .\languages\* -Destination .\dist\languages -Recurse -Force
.\dist\esp_pacburn.exe
```

### 作成したEXEの場所

```text
ESP_PAC_1.0.0/
├── ESP_PACMAN/
│   └── dist/
│       ├── esp_pacman.exe
│       └── languages/
└── ESP_PACBURN/
    └── dist/
        ├── esp_pacburn.exe
        └── languages/
```

外部言語ファイルは、それぞれの EXE と同じ階層にある languages フォルダーに置きます。標準の言語ファイルに日本語などが含まれています。languages を置かない場合、アプリの組込み言語である英語が使用されます。

EXE 作成には同梱の spec ファイルを使用します。PyInstaller が通常の解析では検出できないデータや依存ライブラリを収集する設定が記述されています。

## 7. 開発を終了・再開する

仮想環境の使用を終了する場合：

```powershell
deactivate
```

次回の作業開始時には pacman_tools を VS Code で開き、必要に応じて改めて仮想環境を有効にします。

```powershell
.\.venv\Scripts\Activate.ps1
```

一度作成した同じ場所の仮想環境は、そのまま再利用できます。新しい PC や新しい作業フォルダーでは、仮想環境をコピーせず、本手順で再構築します。

## 補足：ソースコードの公開と開発環境の再現

GitHub に公開するソースコードに .venv、build、dist、__pycache__ などの開発時に生成されるフォルダーをそのまま混ぜる必要はありません。必要な依存関係、バージョン、spec ファイル、言語ファイル、ライセンス文書などを配布することで、第三者が環境を構築できるようにします。

同じ Python とライブラリのバージョンを指定することは再現性を高めます。ただし、現在の requirements ファイルはすべての配布物をハッシュで固定した完全なロックファイルではなく、生成される EXE がバイト単位で同一になることを保証するものでもありません。

また、EXE の起動確認に加え、配布前には Python 未導入の Windows PC で実機書き込みを評価し、実際に含まれる依存ソフトウェアのライセンスや必要な対応ソース等を確認してください。

## 参考

- Python venv: https://docs.python.org/ja/3/library/venv.html
- pip install: https://pip.pypa.io/en/stable/cli/pip_install/
- VS Code Python environments: https://code.visualstudio.com/docs/python/environments
