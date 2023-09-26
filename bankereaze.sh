#!/bin/bash

FRONTEND_PORT=3000
BACKEND_PORT=5000

function install_deps() {  
    echo "1. Updating linux packages"
    sudo apt update
    sudo apt install -y curl

    echo "Checking if mamba is present"
    if [ "`which mamba`" == "" ]
    then 
        echo "mamba does not exist" 
        echo "Installing mamba"
        curl -L -O "https://github.com/conda-forge/miniforge/releases/latest/download/Mambaforge-$(uname)-$(uname -m).sh"
        bash Mambaforge-$(uname)-$(uname -m).sh
    fi

    if [ "`mamba env list | awk '{print $1}' | grep "bot"`" == "bot" ]
    then
        name=$(cat /dev/urandom | tr -dc 'a-zA-Z0-9' | fold -w 10 | head -n 1)
        env_name="bot_${name}"
        echo "Environment named bot already exists creating a environment named ${env_name}"
    else
        env_name="bot"
        echo "Creating a environment named ${env_name}"
    fi
    mamba env create -f environment.yml -n ${env_name}
    echo "Activating the environment"
    mamba activate ${env_name}

    echo "Installing node packages"
    cd frontend
    npm install 

    cd -
}  

function frontend_start() {
    if [ "`lsof -t -i :${FRONTEND_PORT}`" != '' ]
    then
        kill -9 $(lsof -t -i :${FRONTEND_PORT})
        cd "/home/atharva_inamdar/bankereaze/frontend"
        mamba activate bot
        nohup npm start &
        cd ..
    else
        cd "/home/atharva_inamdar/bankereaze/frontend"
        mamba activate bot
        nohup npm start &
        cd ..
    fi
} 

function backend_start() {
    if [ "`lsof -t -i :${BACKEND_PORT}`" != '' ]
    then
        echo "Killing the process already running on ${BACKEND_PORT}"
        kill -9 $(lsof -t -i :${BACKEND_PORT})
        cd "/home/atharva_inamdar/bankereaze/backend/venv"
        mamba activate bot
        nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" wsgi:app &
        cd ..
    else
        cd "/home/atharva_inamdar/bankereaze/backend/venv"
        mamba activate bot
        nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" wsgi:app &
        echo "Bot is now ready"
        cd .. 
    fi
} 

function frontend_stop() {
    if [ "`lsof -t -i :${FRONTEND_PORT}`" == '' ]
    then
        echo "Frontend not running on port ${FRONTEND_PORT}"
    else
        kill -9 $(lsof -t -i :${FRONTEND_PORT})
        echo "Frontend is now stopped"
    fi
}

function backend_stop() {
    if [ "`lsof -t -i :${BACKEND_PORT}`" == '' ]
    then
        echo "Backend not running on port ${BACKEND_PORT}"
    else
        kill -9 $(lsof -t -i :${BACKEND_PORT})
        echo "Backend is now stopped"
    fi 
    
}

function stop() {
    frontend_stop
    backend_stop
    echo "Application is now stopped"
}

function start() {
    frontend_start
    backend_start
}

function frontend_restart() {
    frontend_stop
    frontend_start
}

function backend_restart() {
    backend_stop
    backend_start
}

function restart() {
    frontend_restart
    backend_restart
}

function usage() {
    cat <<EOF
        Usage: bankereaze <command> 
        where command can be:
        1. install : Install all the dependencies 
        2. frontend-start : Start the frontend at port 3000
        3. frontend-stop : Stop the frontend server
        4. backend-start : Start the backend at port 5000
        5. backend-stop : Stop the backend server
        6. restart : Restart both frontend and backend
        7. stop : Stop both frontend and backend
        8. start : Start both frontend and backend
        9. frontend-restart : Restart only frontend server
        10. backend-restart : Restart only backend server
        Examples
            bankereaze start     Start the application
            bankereaze stop      Stop the application
EOF
}

if [ $# -ne 1 ]
then 
usage
exit 1
fi


command="$1"  
echo ${command}
case ${command} in
    "install")
        install_deps
        ;;
    "frontend-start")
        frontend_start
        ;;
    "frontend-stop")
        frontend_stop
        ;;
    "backend-start")
        backend_start
        ;;
    "backend-stop")
        backend_stop
        ;;
    "frontend-restart")
        frontend_restart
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
        ;;
esac
