"""This module implements the DbAdapter interface for Flywheel.
"""

# Author: Ling Thio <ling.thio@gmail.com>
# Copyright (c) 2013 Ling Thio

# Non-system imports are moved into the methods to make them an optional requirement

import uuid

from flask_user.db_adapters import DbAdapterInterface


class DynamoDbAdapter(DbAdapterInterface):
    """ Implements the DbAdapter interface to find, add, update and delete
    database objects using Flywheel.
    """

    def __init__(self, app, db):
        """Args:
            app(Flask): The Flask appliation instance.
            db(Engine): The Flywheel engine.

        | Example:
        |    app = Flask(__name__)
        |    db = flywheel.Engine()
        |    db_adapter = DynamoDbAdapter(app, db)
        """
        # This no-op method is defined to show it in Sphinx docs in order 'bysource'
        super(DynamoDbAdapter, self).__init__(app, db)
        self.engine = getattr(db, 'engine', db)

    def add_object(self, object):
        """Add object to db session. Only for session-centric object-database mappers."""
        if object.id is None:
            object.id = str(uuid.uuid4())
        self.engine.save(object)

    def get_object(self, ObjectClass, id):
        """ Retrieve object of type ``ObjectClass`` by ``id``.

        | Returns object on success.
        | Returns None otherwise.
        """
        resp = self.engine.get(ObjectClass, [id])
        return resp[0] if resp else None

    def find_objects(self, ObjectClass, **kwargs):
        """ Retrieve all objects of type ``ObjectClass``,
        matching the filters specified in ``**kwargs`` -- case sensitive.
        """
        filters = []
        for field_name, field_value in kwargs.items():

            # Make sure that ObjectClass has a 'field_name' property
            field = getattr(ObjectClass, field_name, None)
            if field is None:
                raise KeyError("DynamoDBAdapter.find_objects(): Class '%s' has no field '%s'." % (ObjectClass, field_name))
            filters.append(field == field_value)

        try:
            # A query is fast, but needs an index for these fields
            return self.engine.query(ObjectClass).filter(*filters).all()
        except ValueError:
            return self.engine.scan(ObjectClass).filter(*filters).all()

    def find_first_object(self, ObjectClass, **kwargs):
        """ Retrieve the first object of type ``ObjectClass``,
        matching the filters specified in ``**kwargs`` -- case sensitive.
        """
        return next(iter(self.find_objects(ObjectClass, **kwargs)), None)

    def ifind_first_object(self, ObjectClass, **kwargs):
        """ Retrieve the first object of type ``ObjectClass``,
        matching the specified filters in ``**kwargs`` -- case insensitive.

        | If USER_IFIND_MODE is 'nocase_collation' this method maps to find_first_object().
        | If USER_IFIND_MODE is 'ifind' this method performs a case insensitive find.

        DynamoDB has no case insensitive search, so 'ifind' reads the entire table.
        Large sites should store lower case emails and usernames, and use 'nocase_collation'.
        """
        # Call regular find() if USER_IFIND_MODE is nocase_collation
        if self.user_manager.USER_IFIND_MODE=='nocase_collation':
            return self.find_first_object(ObjectClass, **kwargs)

        for object in self.engine.scan(ObjectClass):
            if all((getattr(object, field_name) or '').lower() == field_value.lower()
                   for field_name, field_value in kwargs.items()):
                return object
        return None

    def save_object(self, object, **kwargs):
        """ Save object. Only for non-session centric Object-Database Mappers."""
        self.engine.sync(object)

    def delete_object(self, object):
        """ Delete object specified by ``object``. """
        self.engine.delete(object)

    def commit(self):
        """This method does nothing for DynamoDbAdapter.
        """


    # Database management methods
    # ---------------------------

    def create_all_tables(self):
        """Create database tables for all data-models that are registered with the engine."""
        self.engine.create_schema()

    def drop_all_tables(self):
        """Drop all tables.

        .. warning:: ALL DATA WILL BE LOST. Use only for automated testing.
        """
        self.engine.delete_schema()
