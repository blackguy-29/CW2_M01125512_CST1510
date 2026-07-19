Cyber Incident-How to set up and run


1. Install Required Libraries
Open your terminal and in the project's root folder intall teh required Python libraries
python -m pip install -r Requirements.txt

2. Add your Groq API Key
The AI chat needs a groq API key to work
	1. Open the file in any text editor
	2. Paste your active Groq key inside the double quotes on this line:
	   Paste your qro apikey here: "YOUR_GROQ_KEY_HERE"

3. Run the project
Open the project folder (CW2_M01125512_CST1510) in your IDE (like VS Code), open a terminal window at the project root, and run:
python -m streamlit run main.py


Testing and logging in
Once the project is running, the app should open automatically in your browser.
You can login using 2 ways. Either by registering a new account or by the built-in admin profile.
Credentials for admin:
	Username: admin
	Password: admin