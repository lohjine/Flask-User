from setuptools import find_packages, setup

__title__       = 'Flask-User'
__description__ = 'Customizable User Authentication & User Management: Register, Confirm, Login, Change username/password, Forgot password and more.'
__version__     = '1.1.0'
__url__         = 'https://github.com/lingthio/Flask-User'
__author__      = 'Ling Thio'
__author_email__= 'ling.thio@gmail.com'
__maintainer__  = 'Ling Thio'
__license__     = 'MIT'
__copyright__   = '(c) 2013 Ling Thio'


# Read long description from README.rst file
def load_readme():
    with open('README.rst', encoding='utf-8') as f:
        return f.read()


setup(
    name=__title__,
    version=__version__,
    description=__description__,
    long_description=load_readme(),
    keywords='Flask User Authorization Account Management Registration Username Email Confirmation Forgot Reset Password Invitation',
    url=__url__,
    author=__author__,
    author_email=__author_email__,
    license=__license__,

    platforms='any',
    classifiers=[
        'Development Status :: 5 - Production/Stable',
        'Environment :: Web Environment',
        'Framework :: Flask',
        'Intended Audience :: Developers',
        'Natural Language :: Chinese (Simplified)',
        'Natural Language :: Dutch',
        'Natural Language :: English',
        'Natural Language :: German',
        'Natural Language :: Spanish',
        'Natural Language :: Finnish',
        'Natural Language :: French',
        'Natural Language :: Italian',
        'Natural Language :: Persian',
        'Natural Language :: Polish',
        'Natural Language :: Russian',
        'Natural Language :: Slovak',
        'Natural Language :: Swedish',
        'Natural Language :: Turkish',
        'Natural Language :: Ukrainian',
        'Operating System :: OS Independent',
        'Programming Language :: Python',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'Programming Language :: Python :: 3.14',
        'Topic :: Internet :: WWW/HTTP :: Dynamic Content',
        'Topic :: Security',
        'Topic :: Software Development',
        'Topic :: Software Development :: Libraries',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],

    packages=find_packages(include=['flask_user', 'flask_user.*'], exclude=['flask_user.tests', 'flask_user.tests.*']),
    include_package_data=True,    # Tells setup to use MANIFEST.in
    zip_safe=False,    # Do not zip as it will make debugging harder

    python_requires='>=3.10',
    install_requires=[
        'bcrypt>=4,<5',
        'cryptography>=42',
        'email-validator>=2.2',
        'Flask>=3.0,<4',
        'Flask-Login>=0.6.3',
        'Flask-Mail>=0.9.1',
        'Flask-SQLAlchemy>=3.1',
        'Flask-WTF>=1.2',
        'passlib>=1.9',
    ],
    extras_require={
        'i18n': [
            'Flask-Babel>=4',
        ],
        'auth0': [
            'requests>=2.32',
        ],
        'mongo': [
            'mongoengine',
        ],
        'pynamodb': [
            'pynamodb',
        ],
        'dynamodb': [
            'flywheel',
        ],
        'sendgrid': [
            'sendgrid>=6',
        ],
        'sendmail': [],    # Uses the sendmail program. Kept for existing requirements files.
        'all-optional': [
            'Flask-Babel>=4',
            'requests>=2.32',
            'mongoengine',
            'pynamodb',
            'flywheel',
            'sendgrid>=6',
        ],
    },
)
