#!/data/data/com.termux/files/usr/bin/bash

set -e

echo "================================"
echo "       NEXORA INSTALLER"
echo "================================"

pkg update -y
pkg install python git -y

cd "$HOME"

if [ -d "$HOME/NEXORA" ]; then
    echo "Folder NEXORA sudah tersedia."
else
    git clone https://github.com/NEXORA-bash/NEXORA.git
fi

cd "$HOME/NEXORA"

python -m pip install -r requirements.txt

cat > "$HOME/nexora-start" <<'LAUNCH'
#!/data/data/com.termux/files/usr/bin/bash
cd "$HOME/NEXORA"
python nexora.py
cd "$HOME"
LAUNCH

chmod +x "$HOME/nexora-start"

touch "$HOME/.bashrc"

sed -i '\|# NEXORA AUTO START BEGIN|, \|# NEXORA AUTO START END|d' "$HOME/.bashrc"

cat >> "$HOME/.bashrc" <<'AUTO'
# NEXORA AUTO START BEGIN
case $- in
    *i*) if [ -f "$HOME/nexora-start" ]; then "$HOME/nexora-start"; fi ;;
esac
# NEXORA AUTO START END
AUTO

echo "================================"
echo "NEXORA BERHASIL DIPASANG!"
echo "================================"
echo "Jalankan ulang Termux untuk memulai."
