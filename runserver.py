from example_apps.quickstart_app import create_app

app = create_app()

app.run(port=5000, debug=True)    # Never expose the debugger with host='0.0.0.0'

