#!/bin/bash

BACKEND_PORT=5000
PDF_SERVER_PORT=8000
HTTPS_PROXY="http://185.46.212.88:443"
BACKEND_PATH="$(dirname "$(realpath $0)")"
NUM_WORKERS=4
MENV_NAME="bot1"
EXECUTABLE_PATH="/datadir/complieaze-webapp-v1.4.4"
function install_deps() {  
    echo "1. Updating Linux packages"
    sudo apt update
    sudo apt install -y curl

    echo "Checking if mamba is present"
    if [ "`which mamba`" == "" ]; then 
        echo "mamba does not exist" 
        echo "Installing mamba"
        curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Mambaforge-$(uname)-$(uname -m).sh"
        bash Mambaforge-$(uname)-$(uname -m).sh
    fi

    if [ "`mamba env list | awk '{print $1}' | grep 'bot'`" == "bot" ]; then
        name=$(cat /dev/urandom | tr -dc 'a-zA-Z0-9' | fold -w 10 | head -n 1)
        env_name="bot_${name}"
        echo "Environment named bot already exists. Creating a new environment named ${env_name}"
    else
        env_name="bot"
        echo "Creating an environment named ${env_name}"
    fi

    mamba env create -f environment.yml -n ${env_name}
    echo "Activating the environment"
    mamba activate ${env_name}

    echo "Installing node packages"
    cd frontend
    npm install 
    npm run build
    cd -
}  

function backend_start() {
    if [ "`lsof -t -i :${BACKEND_PORT}`" != '' ]; then
        echo "Killing the process already running on ${BACKEND_PORT}"
        sudo kill -9 $(lsof -t -i :${BACKEND_PORT})
    fi
    echo "in backend start"
    cd $BACKEND_PATH

    $EXECUTABLE_PATH -i "0.0.0.0" -p ${BACKEND_PORT} --timeout 180 -w ${NUM_WORKERS}
    
    echo "Backend started on port ${BACKEND_PORT}"
}


function backend_stop() {
    echo "in backend stop"
    if [ "`lsof -t -i :${BACKEND_PORT}`" == '' ]; then
        echo "Backend not running on port ${BACKEND_PORT}"
    else
        sudo kill -9 $(lsof -t -i :${BACKEND_PORT})
        echo "Backend is now stopped"
    fi
}

function stop() {
    backend_stop
    echo "Application is now stopped"
}

function start() {
    backend_start
}

function backend_restart() {
    backend_stop
    backend_start
}

function restart() {
    backend_restart
}

function usage() {
    cat <<EOF
Usage: bankereaze <command>
Commands:
  install          Install all the dependencies
  backend-start    Start the backend at port 5000
  backend-stop     Stop the backend server
  backend-restart  Restart the backend server
  start            Start the application (frontend and backend)
  stop             Stop the application (frontend and backend)
  restart          Restart the application (frontend and backend)

Examples:
  bankereaze start     Start the application
  bankereaze stop      Stop the application
EOF
}

if [ $# -ne 1 ]; then 
    usage
    exit 1
fi

command="$1"
case ${command} in
    "install")
        install_deps
        ;;
    "backend-start")
        backend_start
        ;;
    "backend-stop")
        backend_stop
        ;;
    "backend-restart")
        backend_restart
        ;;
    "start")
        start
        ;;
    "stop")
        stop
        ;;
    "restart")
        restart
        ;;
    *)
        echo "Enter a valid command"
        usage
        ;;
esac

