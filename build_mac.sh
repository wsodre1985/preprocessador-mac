#!/bin/bash
# build_mac.sh
# Este script deve ser executado em um macOS para gerar o pacote DMG.
# Ele baixa as dependências (Tesseract), empacota as bibliotecas dinâmicas
# (.dylib) e roda o PyInstaller para gerar o App e depois o DMG.

set -e # Sai se houver erro

echo "=========================================="
echo "Iniciando build para macOS"
echo "=========================================="

# 1. Verifica se o Homebrew está instalado
if ! command -v brew &> /dev/null; then
    echo "Homebrew não encontrado. Por favor, instale o Homebrew primeiro:"
    echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    exit 1
fi

echo "[+] Instalando dependências do sistema (tesseract, dylibbundler, create-dmg)..."
brew install tesseract tesseract-lang dylibbundler create-dmg

# Descobrir onde o brew instala as coisas (Apple Silicon = /opt/homebrew, Intel = /usr/local)
BREW_PREFIX=$(brew --prefix)
TESSERACT_PATH="$BREW_PREFIX/bin/tesseract"
TESSDATA_PATH="$BREW_PREFIX/share/tessdata"

if [ ! -f "$TESSERACT_PATH" ]; then
    echo "Erro: Tesseract não encontrado no caminho do Homebrew ($TESSERACT_PATH)."
    exit 1
fi

echo "[+] Preparando binários do Tesseract para empacotamento offline..."
rm -rf tesseract_bin
mkdir -p tesseract_bin

# Copia o executável principal
cp "$TESSERACT_PATH" tesseract_bin/

# Usa o dylibbundler para empacotar todas as bibliotecas dinâmicas do tesseract
# de forma que fiquem relativas ao executável (dentro de tesseract_bin/libs)
echo "[+] Empacotando dylibs (isso pode demorar alguns segundos)..."
dylibbundler -od -b -x tesseract_bin/tesseract -d tesseract_bin/libs -p @executable_path/libs

# Copia os dados de idioma (inglês padrão e português)
echo "[+] Copiando tessdata..."
mkdir -p tesseract_bin/tessdata
cp "$TESSDATA_PATH/eng.traineddata" tesseract_bin/tessdata/ 2>/dev/null || true
cp "$TESSDATA_PATH/por.traineddata" tesseract_bin/tessdata/ 2>/dev/null || true

# Configurações do Python
echo "[+] Instalando dependências Python (PyInstaller, etc)..."
# É recomendado rodar isso dentro de um ambiente virtual (venv)
pip3 install pyinstaller pytesseract pymupdf tkinterdnd2 pillow

# Limpar builds antigos
rm -rf build dist

echo "[+] Rodando PyInstaller..."
pyinstaller preprocessar_gui_mac.spec --clean

APP_PATH="dist/preprocessar_gui.app"
if [ ! -d "$APP_PATH" ]; then
    echo "Erro: O arquivo .app não foi gerado em $APP_PATH."
    exit 1
fi

echo "[+] Gerando arquivo .dmg..."
DMG_NAME="PreprocessadorPje.dmg"
rm -f "$DMG_NAME"

create-dmg \
  --volname "Preprocessador PJE" \
  --window-pos 200 120 \
  --window-size 600 400 \
  --icon-size 100 \
  --icon "preprocessar_gui.app" 175 120 \
  --hide-extension "preprocessar_gui.app" \
  --app-drop-link 425 120 \
  "$DMG_NAME" \
  "$APP_PATH"

echo "=========================================="
echo "Sucesso! Arquivo DMG gerado: $DMG_NAME"
echo "Distribua este arquivo para os usuários finais no Mac."
echo "=========================================="
