"""`flet.testing` closes what it opens, so tests that turn warnings into errors
don't fail with `ResourceWarning`."""

import asyncio
import gc
import warnings

import pytest

from flet.testing.remote_tester import RemoteTester
from flet.utils.network import get_free_tcp_port


def _resource_warnings(caught: list[warnings.WarningMessage]) -> list[str]:
    """Collects garbage, then returns the messages of the `ResourceWarning`s in
    `caught`."""
    gc.collect()
    return [str(w.message) for w in caught if issubclass(w.category, ResourceWarning)]


class TestResourceWarnings:
    """Resources `flet.testing` opens are closed once they're no longer used."""

    def test_get_free_tcp_port_closes_its_socket(self):
        """The socket that finds a free port is closed before the port is
        returned."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            port = get_free_tcp_port()
            leaked = _resource_warnings(caught)

        assert 0 < port < 65536
        assert not [m for m in leaked if "socket" in m]

    @pytest.mark.asyncio
    async def test_remote_tester_closes_the_connection_of_a_client_that_left(self):
        """When the client disconnects, the tester closes its end of the
        connection."""
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", ResourceWarning)
            tester = RemoteTester()
            port = await tester.start()
            try:
                _, client = await asyncio.open_connection("127.0.0.1", port)
                await asyncio.wait_for(tester._connected.wait(), timeout=5)
                client.close()
                await client.wait_closed()
                await asyncio.wait_for(tester._closed.wait(), timeout=5)
            finally:
                await tester.stop()
            leaked = _resource_warnings(caught)

        assert not [m for m in leaked if "StreamWriter" in m]
