"""Development commands. Install Fabric with ``pip install fabric``, and list them with ``fab --list``."""

from fabric import task


@task
def runserver(c):
    """Run the quickstart app."""
    c.run('python runserver.py')

@task
def runapp(c, appname):
    """Run an example app, for example: fab runapp basic_app"""
    c.run('python example_apps/%s.py' % appname, env={'PYTHONPATH': '.'})

@task
def babel(c, command):
    """Manage translations: fab babel extract, then: fab babel update"""
    # Generate the .pot file from source code files
    if command == 'extract':
        c.run('pybabel extract -F flask_user/translations/babel.cfg -k lazy_gettext -c NOTE'
                ' -o flask_user/translations/flask_user.pot --project Flask-User flask_user')

    # Update .po files from the .pot file. They do not need to be compiled.
    elif command == 'update':
        c.run('pybabel update -i flask_user/translations/flask_user.pot --domain=flask_user --output-dir flask_user/translations')

@task
def test(c):
    """Run the automated tests."""
    c.run('python -m pytest flask_user/tests')

@task
def cov(c):
    """Run the automated tests, and show which lines they do not cover."""
    c.run('python -m pytest --cov flask_user --cov-report term-missing'
            ' --cov-config flask_user/tests/.coveragerc flask_user/tests')

@task
def tox(c):
    """Run the automated tests with all supported Python versions."""
    c.run('tox')

@task
def docs(c, rebuild=False):
    """Build the documentation."""
    c.run('sphinx-build -b html -a %s docs/source ../builds/flask_user1/docs' % ('-E' if rebuild else ''))

@task
def start_mongodb(c):
    """Start a MongoDB server for example_apps/mongodb_app.py."""
    c.run('mongod -dbpath ~/mongodb/data/db')

@task
def build_dist(c):
    """Build the distribution files in dist/."""
    c.run('rm -f dist/*')
    c.run('python -m build')

@task(build_dist)
def upload_to_pypi(c):
    """Build the distribution files, and upload them to PyPI."""
    c.run('twine upload dist/*')
