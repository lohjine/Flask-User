"""This module implements the DbAdapter interface for MongoEngine.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

# Non-system imports are moved into the methods to make them an optional requirement

from flask_user.db_adapters import DbAdapterInterface


class MongoDbAdapter(DbAdapterInterface):
    """ Implements the DbAdapter interface to find, add, update and delete
    database objects using MongoEngine.
    """

    def __init__(self, app, db):
        """Args:
            app(Flask): The Flask appliation instance.
            db: Not used. Call ``mongoengine.connect()`` in your app.

        | Example:
        |    app = Flask(__name__)
        |    mongoengine.connect(host='mongodb://localhost:27017/my_app')
        |    db_adapter = MongoDbAdapter(app, None)
        """
        # This no-op method is defined to show it in Sphinx docs in order 'bysource'
        super(MongoDbAdapter, self).__init__(app, db)

    def add_object(self, object):
        """ Add a new object to the database.

        | Session-based ODMs would call something like ``db.session.add(object)``.
        | Object-based ODMs would call something like ``object.save()``.
        """
        object.save()

    def get_object(self, ObjectClass, id):
        """ Retrieve object of type ``ObjectClass`` by ``id``.

        | Returns object on success.
        | Returns None otherwise.
        """
        from mongoengine.errors import ValidationError    # Raised when id is not a valid ObjectId

        try:
            object = ObjectClass.objects.get(id=id)
        except (ObjectClass.DoesNotExist, ObjectClass.MultipleObjectsReturned, ValidationError):
            object = None
        return object

    def find_objects(self, ObjectClass, **kwargs):
        """ Retrieve all objects of type ``ObjectClass``,
        matching the specified filters in ``**kwargs`` -- case sensitive.
        """
        return ObjectClass.objects(**kwargs).all()

    def find_first_object(self, ObjectClass, **kwargs):
        """ Retrieve the first object of type ``ObjectClass``,
        matching the specified filters in ``**kwargs`` -- case sensitive.
        """

        # Retrieve first object -- case sensitive
        return ObjectClass.objects(**kwargs).first()

    def ifind_first_object(self, ObjectClass, **kwargs):
        """ Retrieve the first object of type ``ObjectClass``,
        matching the specified filters in ``**kwargs`` -- case insensitive.

        | If USER_IFIND_MODE is 'nocase_collation' this method maps to find_first_object().
        | If USER_IFIND_MODE is 'ifind' this method performs a case insensitive find.
        """
        # Call regular find() if USER_IFIND_MODE is nocase_collation
        if self.user_manager.USER_IFIND_MODE=='nocase_collation':
            return self.find_first_object(ObjectClass, **kwargs)

        # Convert ...(email=value) to ...(email__iexact=value)
        iexact_kwargs = {}
        for key, value in kwargs.items():
            iexact_kwargs[key+'__iexact'] = value
        # Retrieve first object -- case insensitive
        return ObjectClass.objects(**iexact_kwargs).first()

    def save_object(self, object, **kwargs):
        """ Save object to database.

        | Session-based ODMs would do nothing.
        | Object-based ODMs would do something like object.save().
        """
        object.save()

    def delete_object(self, object):
        """ Delete object from database.
        """
        object.delete()

    def commit(self):
        """Save all modified session objects to the database.

        | Session-based ODMs would call something like ``db.session.commit()``.
        | Object-based ODMs would do nothing.
        """
        pass


    # Database management methods
    # ---------------------------

    def create_all_tables(self):
        """This method does nothing for MongoDbAdapter."""
        pass

    def drop_all_tables(self):
        """Drop the document collections of the User, UserEmail and UserInvitation classes.

        .. warning:: ALL DATA WILL BE LOST. Use only for automated testing.
        """

        db_manager = self.user_manager.db_manager
        for ObjectClass in (db_manager.UserClass, db_manager.UserEmailClass, db_manager.UserInvitationClass):
            if ObjectClass:
                ObjectClass.drop_collection()
