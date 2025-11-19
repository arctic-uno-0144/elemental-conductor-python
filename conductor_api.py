"""
# Elemental Conductor API

A Python module for the Elemental Conductor API.

## References
    
    - Elemental CL3 API Docs: https://docs.aws.amazon.com/elemental-cl3/latest/apireference/working-with-the-api.html
    - Python Requests Library: https://requests.readthedocs.io/en/latest/

## TODO

    - Take params as input for functions, and build the XML for commands.
    - Implement GET checks automatically for DELETE commands.
    - Add an endpoint for the Angular API commands used by the Elemental GUI.
    - Create functions to parse the responses.


:author: Shayne Reese
:requires: requests==2.32.3
"""
from hashlib import md5
from time import time, sleep
from os import getenv, path

import requests


# Set ENV_VARS or replace with Elemental API credentials here
# https://docs.aws.amazon.com/elemental-cl3/latest/configguide/conductor-live-config-users.html
# https://docs.aws.amazon.com/elemental-cl3/latest/apireference/using-api-with-user-authentication-enabled.html
ELEMENTAL_USER = getenv("ELEMENTAL_API_USER")
ELEMENTAL_KEY = getenv("ELEMENTAL_API_KEY")


# Define Classes
class ApiSession:

    def __init__(
        self,
        api_url: str,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Class to store API session information.

        :param str api_url: Target Conductor IP/hostname.
        :param str api_user: Conductor API Username.
        :param str api_key: Conductor API key.
        """
        if not isinstance(api_url, str) or api_url == "":
            raise ValueError("Missing `api_url` parameter.")
        self.url = api_url
        # Check for credentials first
        if all((api_user, api_key)):
            self.user = api_user
            self.key = api_key
        elif all((ELEMENTAL_USER, ELEMENTAL_KEY)):
            # Init from ENV_VARS
            self.user = ELEMENTAL_USER
            self.key = ELEMENTAL_KEY
        else:
            raise ValueError("No credentials found, initilize with " 
                             "`api_user` or `api_key` parameters."
                             "Or set `ELEMENTAL_API_USER` and `ELEMENTAL_API_KEY`"
                             "environmental variables."
            )


class Conductor:

    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Master Conductor class that acts as a wrapper for
            the API session and the endpoints for the Conductor API.
        """
        if session:
            self.session = session
        elif api_url:
            self.session = ApiSession(
                api_url=api_url,
                api_user=api_user,
                api_key=api_key
            )
        else:
            raise ValueError(
                "Missing required parameters for initilizing ApiSession."
            )
        # Initilize API Endpoints
        self.profiles = Profiles(session=self.session)
        self.channels = Channels(session=self.session)
        self.live_events = LiveEvents(session=self.session)
        self.reports = Reports(session=self.session)


class ApiEndpoint:

    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Base object to initilize ApiSession for Elemental Conductor API endpoints.

        :param ApiSession session: Initilized API session object.
        :param str api_url: Target Conductor IP/hostname.
        :param str api_user: Conductor API Username.
        :param str api_key: Conductor API key.
        """
        if session:
            self.session = session
        elif api_url:
            self.session = ApiSession(
                api_url=api_url,
                api_user=api_user,
                api_key=api_key
            )
        else:
            raise ValueError(
                "Missing required parameters for creating an ApiSession"
            )


class Profiles(ApiEndpoint):

    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Handler for Elemental Conductor Profile API requests.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/working-with-profiles.html

        :param ApiSession session: Initilized API session object.
        :param str api_url: Target Conductor IP/hostname.
        :param str api_user: Conductor API Username.
        :param str api_key: Conductor API key.
        """
        super().__init__(
            session=session,
            api_url=api_url,
            api_user=api_user,
            api_key=api_key
        )

    def create(self, xml: str) -> str:
        """
            Create an Elemental Conductor profile.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/post-create-a-profile.html

        :param str xml: Path or string of the XML profile template file.
        :returns: The text content of the response from the Conductor.
                  If successful, contains the XML of the newly created profile.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path="/profiles",
            r_method="POST",
            r_data=profile_xml
        )
        return res.text

    def list(self) -> str:
        """
            List all profiles available on the Conductor.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/get-list-of-profiles.html

        :returns: The text content of the response from the Conductor.
                  If successful, profiles from the Conductor
                  can be JSON or XML formatted, based on `Accept` request header.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path="/profiles"
        )
        return res.text

    def get(self, profile_id: int | str, clean: bool = True) -> str:
        """
            Get an Elemental Conductor profile XML.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/get-attributes-of-profiles.html

        :param int|str profile_id: ID of the profile to download from Conductor.
        :param bool clean: Apply the `clean` parameter to the request (see: API doc above).
        :returns: The text content of the response from the Conductor.
                  If successful, contains the profile XML.
        :rtype: str
        """
        if clean is False:
            res = elemental_request(
                session=self.session,
                r_path=f"/profiles/{profile_id}"
            )
        else:
            res = elemental_request(
                session=self.session,
                r_path=f"/profiles/{profile_id}",
                r_params={"clean": "true"}
            )
        return res.text

    def delete(self, profile_id: int | str) -> str:
        """
            Delete an Elemental Conductor profile.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/delete-a-profile.html

            > First verify that the profile is not being used:
            >    Do a GET Channel List and make sure this
            >    profile is not associated with any channel.

        :param int|str profile_id: ID of the profile to download from Conductor.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        elemental_request(
            session=self.session,
            r_path=f"/profiles/{profile_id}",
            r_method="DELETE"
        )
        # Give some time to process
        sleep(0.5)
        # See if the profile still exists
        res = self.get(profile_id)
        return res.text


class Channels(ApiEndpoint):

    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Handler for Elemental Conductor Channel API requests.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/working-with-channels.html

        :param ApiSession session: Initilized API session object.
        :param str api_url: Target Conductor IP/hostname. (required)
        :param str api_user: Conductor API Username. (required)
        :param str api_key: Conductor API key. (required)
        """
        super().__init__(
            session=session,
            api_url=api_url,
            api_user=api_user,
            api_key=api_key
        )

    def create(self, xml: str) -> str:
        """
            Create an Elemental Conductor Channel.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/post-create-a-channel.html

        :param str xml: Path or string of the XML for the channel.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path="/channels",
            r_method="POST",
            r_data=channel_xml
        )
        return res.text


    def update(self, channel_id: int | str, xml: str) -> str:
        """
            Update an Elemental Conductor Channel.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/modify-attributes-of-a-channel.html

        :param int|str channel_id: ID of the channel to update.
        :param str xml: String of the XML for the channel to update.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path=f"/channels/{channel_id}",
            r_method="PUT",
            r_data=channel_xml
        )
        return res.text

    def list(self, metacounts: bool = False) -> str:
        """
            List all channels available on the Conductor.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/get-list-of-channels.html

        :param bool metacounts: Should metacount request be used (see docs above).
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Return the results, default response is empty list
        if metacounts is False:
            res = elemental_request(
                session=self.session,
                r_path="/channels"
            )
        else:
            
            res = elemental_request(
                session=self.session,
                r_path="/channels",
                r_params={"metacounts": "true"}
            )
        return res.text

    def get(self, channel_id: int | str) -> str:
        """
            Get an Elemental Conductor Channels Data.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/get-attributes-of-a-channel.html

        :param int|str channel_id: ID of the channel to get information for.
        f
        """
        # Build the path
        r_path = f"/channels/{channel_id}"
        # Make the request
        res = elemental_request(
            session=self.session,
            r_path=r_path
        )
        return res.text

    def delete(self, channel_id: int | str) -> bool:
        """
            Delete an Elemental Conductor Channel.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/delete-a-channel.html

            > First verify that the profile is not being used:
            > Do a GET Channel List and make sure this,
            > channel is in a valid state to delete.

        :param int|str channel_id: ID of the channel to delete.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Make the delete request
        elemental_request(
            session=self.session,
            r_path=f"/profiles/{channel_id}",
            r_method="DELETE"
        )
        # Give some time to process
        sleep(0.5)
        # Check if the Channel still exists
        res = self.get(channel_id)
        return res.text

    def start(self, xml: str) -> str:
        """
            Start one or more Conductor Channels
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/performing-bulk-tasks-start-channels.html

            Example XML body:
            <?xml version="1.0" encoding="UTF-8"?>
            <channel_ids type="array">
              <channel_id>14</channel_id>
              <channel_id>8</channel_id>
              <channel_id>10</channel_id>
            </channel_ids>

        :param str xml: XML input of the channel(s) to start
        :returns: The text content of the response from the Conductor.
                  If successful, contains a task_report.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path="/channels/start",
            r_method="POST",
            r_data=channel_xml
        )
        return res.text

    def stop(self, xml: str) -> str:
        """
            Stop one or more Conductor Channels
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/performing-bulk-tasks-stop-channels.html

            Example XML body:
            <?xml version="1.0" encoding="UTF-8"?>
            <channel_ids type="array">
              <channel_id>14</channel_id>
              <channel_id>8</channel_id>
              <channel_id>10</channel_id>
            </channel_ids>

        :param str xml: XML input of the channel(s) to stop
        :returns: The text content of the response from the Conductor.
                  If successful, contains a task_report.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path="/channels/stop",
            r_method="POST",
            r_data=channel_xml
        )
        return res.text

    def revert(self, channel_id: int | str) -> str:
        """
            Recover a Conductor channel to Idle from (Complete, Error, or Unknown) status
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/monitoring-manage-channels.html#monitoring-manage-channels-reset

        :param int|str channel_id: Id of the channel to revert to Idle.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Make the request
        res = elemental_request(
            session=self.session,
            r_path=f"/channels/{channel_id}/revert",
            r_method="POST",
            r_data=channel_xml
        )
        return res.text


class LiveEvents(ApiEndpoint):

    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Handler for Elemental Conductor LiveEvent Passthrough API requests.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/pass-through-to-live.html
            
            # LiveEvent REST Commands begin on pg 28
            https://docs.aws.amazon.com/elemental-onprem/latest/pdf/live_api.pdf

        :param ApiSession session: Initilized API session object.
        :param str api_url: Target Conductor IP/hostname. (required)
        :param str api_user: Conductor API Username. (required)
        :param str api_key: Conductor API key. (required)
        """
        super().__init__(
            session=session,
            api_url=api_url,
            api_user=api_user,
            api_key=api_key
        )

    def get(self, channel_id: int | str, action: str) -> str:
        """
            Send a passthrough GET command to a channel running on a Live node.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/passthrough-live-event-get-commands.html

        :param int|str channel_id: ID (LiveEvent ID from node, not Conductor Channel ID) to send command to.
        :param str action: Passthrough command to perform.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path=f"/channels/{channel_id}/live_events/{action}"
        )
        return res.text

    def post(self, channel_id: int | str, action: str) -> str | None:
        """
            Send a passthrough POST command to a channel running on a Live node.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/passthrough-live-event-post-commands.html

        :param int|str channel_id: ID (LiveEvent ID from node, not Conductor Channel ID) to send command to.
        :param str action: Passthrough command to perform.
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        res = elemental_request(
            session=self.session,
            r_path=f"/channels/{channel_id}/live_events/{action}",
            r_method="POST"
        )
        return res.text


class Reports(ApiEndpoint):
    
    def __init__(
        self,
        session: ApiSession = None,
        api_url: str = None,
        api_user: str = None,
        api_key: str = None
    ) -> None:
        """
            Handler for Elemental Conductor Report API requests.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/monitoring-query-alerts-messages.html

        :param ApiSession session: Initilized API session object.
        :param str api_url: Target Conductor IP/hostname. (required)
        :param str api_user: Conductor API Username. (required)
        :param str api_key: Conductor API key. (required)
        """
        super().__init__(
            session=session,
            api_url=api_url,
            api_user=api_user,
            api_key=api_key
        )

    def alerts(self, params: dict = None) -> str:
        """
            Check for alerts on the Conductor, with options to filter.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/monitoring-query-alerts-messages-get-a-list-of-alerts.html

        :param dict params: Dictionary of query params to filter alerts
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Make the request
        if params is None:
            res = elemental_request(
                session=self.session,
                r_path="/alerts"
            )
        else:
            res = elemental_request(
                session=self.session,
                r_path="/alerts",
                r_params=params
            )
        return res.text


    def messages(self, params: dict = None) -> str:
        """
            Check for messages from the Conductor, with options to filter.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/monitoring-query-alerts-messages-get-a-list-of-messages.html

        :param dict params: Dictionary of query params to filter messages
        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Make the request
        if params is None:
            res = elemental_request(
                session=self.session,
                r_path="/messages"
            )
        else:
            res = elemental_request(
                session=self.session,
                r_path="/messages",
                r_params=params
            )
        return res.text

    def system_info(self) -> str:
        """
            Get a list of details about the Conductor Live system, including memory, CPU, and network information.
            https://docs.aws.amazon.com/elemental-cl3/latest/apireference/monitoring-query-alerts-messages-get-a-list-of-system-details.html

        :returns: The text content of the response from the Conductor.
        :rtype: str
        """
        # Make the request
        res = elemental_request(
            session=self.session,
            r_path="/system_info"
        )
        return res.text


# Define Functions
def hash_api_key(api_key: str, api_scope: str) -> str:
    """
        Create an MD5 hashed string using the API key, and "scope".
        > Conductor Live 3 API Guide
        >   md5(api_key + md5(url + X-Auth-User + api_key + X-Auth-Expires))

    :param str api_key: The API key for the user. (required)
    :param str api_scope: The string used to create the base hash. (required)
    :returns: MD5 hashed string.
    :rtype: str
    """
    hashed_scope = md5(api_scope.encode("utf-8")).hexdigest()
    return md5(f"{api_key}{hashed_scope}".encode("utf-8")).hexdigest()


def create_elemental_headers(
    elemental_user: str,
    hash_key: str,
    expires: str
) -> dict:
    """
        Create the required headers for the Conductor API request.

    > Note: Adding JSON to the Accept header returns some results in JSON format which allows for
            easier requesting and parsing of things like large lists of profiles and channels,
            but will return different responses than the API docs
            in some cases which only use the XML formatted responses.

    :param str elemental_user: Elemental API user (X-Auth-User) (requried)
    :param str hash_key: MD5 Hashed Elemental API key. (required)
    :param str expires: Expiration date, Unix timestamp string. (required)
    :returns: The request headers as a dictionary.
    :rtype: dict
    """

    return {
        "X-Auth-User": elemental_user,
        "X-Auth-Key": hash_key,
        "X-Auth-Expires": expires,
        "Accept": "application/json, application/xml"
    }


def elemental_request(
    r_path: str,
    session: ApiSession = None,
    api_url: str = None,
    api_user: str = None,
    api_key: str = None,
    r_method: str = None,
    r_params: dict = None,
    r_data: str = None,
) -> requests.Response | None:
    """
        Make a request to the Elemental Conductor API using the requests library.

    :param str r_path: The API path to use. (ex. "/profiles") (required)
    :param session: An ApiSession with session credentials. (optional)
    :param str api_url: Elemental Conductor IP or hostname. (optional)
    :param str api_user: Elemental Conductor API username. (optional)
    :param str api_key: Elemental Conductor API key. (optional)
    :param str r_method: Request method. (default="GET")
    :param dict r_params: Query string parameters as a dictionary. (optional)
    :param str r_data: Request data as a string. (optional)
    :returns: The requests.Response object, or None
    :rtype: requests.Response | None
    """
    # Init API session
    if not session:
        if all((api_url, api_user, api_key)):
            session = ApiSession(
                api_url=api_url,
                api_user=api_user,
                api_key=api_key
            )
        else:
            session = ApiSession()

    # Request experation, (current time + 30s)
    expire = str(int(time()) + 30)

    # Build and hash the request scope
    scope = r_path + session.user + session.key + expire
    hashed_key = hash_api_key(session.key, scope)

    # Build headers
    r_headers = create_elemental_headers(
        session.user, hashed_key, expire
    )

    # Check request method, default to GET
    if not r_method:
        r_method = "GET"

    # Build request params
    params = {
        "method": r_method,
        "url": session.url + r_path,
        "headers": r_headers,
        "timeout": 120
    }
    if r_data:
        params["headers"]["Content-Type"] = "application/xml"
        params["data"] = r_data
    if r_params:
        params["params"] = r_params

    # Debugging: print the assembled request
    import json
    print(json.dumps(params, indent=2))
    
    # Make the request and return the requests.Response object
    return requests.request(**params)
