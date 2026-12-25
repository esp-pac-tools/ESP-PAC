# Windows EXE build / EXE作成手順

評価版RC13・RC7で使用された CPython 3.15.2 (Windows x64) と esptool 5.7.0 の組み合わせを維持します。
1.0.0 の新規仮想環境で両EXEの作成と3種類のパッケージ作成・書込みを確認済みです。実機動作の確認範囲は TEST_RESULTS.txt を参照してください。

## 1. VS Code / PowerShell

詳しい日本語手順: [BUILD_JA.md](BUILD_JA.md)。

ESP_PAC_1.0.0 フォルダーの親を VS Code で開きます。古い仮想環境はコピーせず、新規作成してください。

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip --version
cd ESP_PAC_1.0.0
python -m pip install -r requirements-build.txt
python -m pip check
python -m pip freeze
```

Python 3.15.2 が選択されていることを確認してください。VSCの Python: Select Interpreter で .venv を選択します。
requirements-evaluated.txt は報告済み環境のバージョン記録であり、ハッシュ固定の完全なロックファイルではありません。
PACMAN単体のPython実行は標準ライブラリ（Tkinterを含む）のみ使用します。共通ビルド環境はPACBURNのesptool等もインストールします。

## 2. PACMAN

GUIの確認後は終了してからEXEを作成します。

```powershell
cd ESP_PACMAN
python -m unittest discover -v
python esp_pacman.py
python -m PyInstaller --clean --noconfirm esp_pacman.spec
New-Item -ItemType Directory -Path .\dist\languages -Force | Out-Null
Copy-Item -Path .\languages\* -Destination .\dist\languages -Recurse -Force
.\dist\esp_pacman.exe
cd ..
```

## 3. PACBURN

GUIの確認後は終了してからEXEを作成します。

```powershell
cd ESP_PACBURN
python -m unittest discover -v
python esp_pacburn_modular.py
python -m PyInstaller --clean --noconfirm esp_pacburn_modular.spec
New-Item -ItemType Directory -Path .\dist\languages -Force | Out-Null
Copy-Item -Path .\languages\* -Destination .\dist\languages -Recurse -Force
.\dist\esp_pacburn.exe
cd ..
```

PACBURN は esptool API と esptool のスタブ等のデータを同梱します。
esptool 自体が cryptography に依存しているため、PACBURN の spec に cryptography の収集と
実際の ABI DLL の確認を残しています。独自の暗号モジュールは含みません。
PACMANのspecからはcryptography収集を除きました。
既定の言語は組込み英語、外部 languages は起動時に読み取ります。
前版と混在させず、今回の languages をコピーしてください。

## 4. 公開するバイナリの確認

配布者向けの確認項目です。実際に公開するEXEについて実施してください。

```powershell
python -m PyInstaller.utils.cliutils.archive_viewer -l ESP_PACBURN/dist/esp_pacburn.exe
python -m PyInstaller.utils.cliutils.archive_viewer -l ESP_PACMAN/dist/esp_pacman.exe
python -m pip inspect > build-environment.json
```

PACBURN内に esptool の stub_flasher JSON が含まれること、非公開モジュールが両者に含まれないことを確認。
GUIとEXEプロパティで 1.0.0 と確認し、Python未インストールのWindows PCでも実機書込みを試す。
公開時は実際に含む依存物のライセンス・対応ソース・通知を揃えること（THIRD_PARTY_RELEASE.md）。
