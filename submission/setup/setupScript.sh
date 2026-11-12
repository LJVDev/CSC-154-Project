if [[ "$EUID" -ne 0 ]]; then
    echo "In order to set up the environment you need to switch to root."
    echo "Please run 'sudo ./setupScript.sh' to do this."
    exit 1
fi

echo "Creating symbolic link from ./.venv/bin/activate to current directory"
ln -s ./.venv/bin/activate
echo "Done."
echo "Adding owner executable permission for ./.venv/bin/activate (u+x)"
chmod u+x ./.venv/bin/activate
echo "Done."
echo "Adding owner executable permission for __main__.py (u+x)"
chmod u+x ./__main__.py
echo "Done.\n\n"

echo "Setup is complete"
echo "Installing needed packages"
source ./.venv/bin/activate


