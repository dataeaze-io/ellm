## Installation steps
1. Clone the bankereaze repository using `git clone git@bitbucket.org:dataeaze/bankereaze.git`
1. Run `sudo chmod +x ~/bankereaze/bankereaze.sh`
2. Add `alias bankereaze='source ~/bankereaze/bankereaze.sh'` to your .bashrc file present in your home directory
3. Run `source ~/.bashrc` to apply the changes
4. Run `bankereaze install` to install all the dependencies of the project

## Commands to run the application
### Start the application
`bankereaze start` <br>
After running the above command application will start, you can access it using this [link](http://bankereaze.chat:3000/)
- Stop the application 
`bankereaze stop`
### Restart the application
`bankereaze restart`
### Restart only the backend server 
`bankereaze backend-restart`
### Restart only the frontend server 
`bankereaze frontend-restart`
### Start only the frontend server 
`bankereaze frontend-start`
### Start only the backend server 
`bankereaze backend-start`
### Stop only the frontend server 
`bankereaze frontend-stop`
### Stop only the backend server 
`bankereaze backend-stop`

