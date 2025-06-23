#!/bin/bash

# Script to install a specific version of Google Chrome
# Tested for Debian-based Linux systems.

# Set the version to install
CHROME_VERSION="128.0.6613.137"

# URL to download the specific version
CHROME_DEB_URL="https://dl.google.com/linux/chrome/deb/pool/main/g/google-chrome-stable/google-chrome-stable_${CHROME_VERSION}-1_amd64.deb"

# Temporary file for the installer
TEMP_DEB="/tmp/google-chrome-stable_${CHROME_VERSION}-1_amd64.deb"

# Function to install Google Chrome
install_chrome() {
    echo "Downloading Google Chrome version $CHROME_VERSION..."
    wget -O "$TEMP_DEB" "$CHROME_DEB_URL"

    if [[ $? -ne 0 ]]; then
        echo "Failed to download Google Chrome. Please check the version or URL."
        exit 1
    fi

    echo "Installing Google Chrome..."
    sudo dpkg -i "$TEMP_DEB"

    echo "Fixing dependencies..."
    sudo apt-get -f install -y

    echo "Cleaning up temporary files..."
    rm -f "$TEMP_DEB"

    echo "Installation complete. Verifying version..."
    google-chrome --version
}

# Run the installation
install_chrome
