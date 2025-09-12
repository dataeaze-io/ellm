#!/bin/bash
# set -vx

BACKEND_PORT=5000
PDF_SERVER_PORT=8000
#BACKEND_PATH="bankereaze"
echo $1
echo $0

BACKEND_PATH="$(dirname "$(realpath $0)")"
echo $BACKEND_PATH
NUM_WORKERS=4
MENV_NAME="bot1"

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
    npm run build
    cd -
}  

function uv_sync_deps() {
    echo "🔧 Installing dependencies using uv..."

    if ! command -v uv &> /dev/null; then
        echo "🚫 uv not found. Installing uv using pip..."
        pip install uv || {
            echo "❌ Failed to install uv. Make sure pip is working."
            exit 1
        }
    fi

    uv sync || {
        echo "❌ uv sync failed. Check your pyproject.toml for errors."
        exit 1
    }

    echo "✅ Dependencies installed using uv."
    echo "👉 To activate the environment, run: source .venv/bin/activate"
}




function backend_start() {
    # mkdir -p "../bankeaze_data"
    if [ "`lsof -t -i :${BACKEND_PORT}`" != '' ]
    then
        echo "Killing the process already running on ${BACKEND_PORT}"
        kill -9 $(lsof -t -i :${BACKEND_PORT})
        cd $BACKEND_PATH
        #conda activate ${MENV_NAME}
        source .venv/bin/activate
        # nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" --timeout 180 wsgi:app &
        # nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" -w ${NUM_WORKERS} --timeout 180 --certfile=/etc/letsencrypt/live/complieaze.ai/fullchain.pem --keyfile=/etc/letsencrypt/live/complieaze.ai/privkey.pem wsgi:flask_app &
        nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" -w ${NUM_WORKERS} --timeout 60000  wsgi:flask_app &
        # nohup sudo python gunicorn -w 4 -b :${PDF_SERVER_PORT} --certfile=/etc/letsencrypt/live/complieaze.ai/fullchain.pem --keyfile=/etc/letsencrypt/live/complieaze.ai/privkey.pem pdfview:application &
        # cd ..
    else
        cd $BACKEND_PATH
        #conda activate ${MENV_NAME}
        # nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" --timeout 180 wsgi:app &
        nohup gunicorn --bind "0.0.0.0:${BACKEND_PORT}" -w ${NUM_WORKERS} --timeout 60000  wsgi:flask_app &
        # nohup sudo python gunicorn -w 4 -b :${PDF_SERVER_PORT} --certfile=/etc/letsencrypt/live/complieaze.ai/fullchain.pem --keyfile=/etc/letsencrypt/live/complieaze.ai/privkey.pem pdfview:application &
        echo "Bot is now ready"
        # cd .. 
    fi
} 



function backend_stop() {
    if [ "`lsof -t -i :${BACKEND_PORT}`" == '' ]
    then
        echo "Backend not running on port ${BACKEND_PORT}"
    else
        kill -9 $(lsof -t -i :${BACKEND_PORT})
        kill -9 $(lsof -t -i :${PDF_SERVER_PORT})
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
    "uv-sync")
    uv_sync_deps
    ;;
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
        ;;
esac

