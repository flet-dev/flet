import asyncio
import gc
import warnings

import pytest

from flet.testing.remote_tester import RemoteTester
from flet.utils.network import get_free_tcp_port


def _resource_warnings(caught) -> list[str]:
    gc.collect()
    return [str(w.message) for w in caught if issubclass(w.category, ResourceWarning)]


def test_get_free_tcp_port_closes_its_socket():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        port = get_free_tcp_port()
        leaked = _resource_warnings(caught)

    assert 0 < port < 65536
    assert not [m for m in leaked if "socket" in m]


@pytest.mark.asyncio
async def test_remote_tester_closes_writer_after_client_disconnects():
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", ResourceWarning)
        await _connect_and_disconnect()
        leaked = _resource_warnings(caught)

    assert not [m for m in leaked if "StreamWriter" in m]


async def _connect_and_disconnect():
    tester = RemoteTester()
    port = await tester.start()
    try:
        _, client_writer = await asyncio.open_connection("127.0.0.1", port)
        await asyncio.wait_for(tester._connected.wait(), timeout=5)

        client_writer.close()
        await client_writer.wait_closed()
        await asyncio.wait_for(tester._closed.wait(), timeout=5)
        # Let `_handle_client` finish after the connection was cleaned up.
        for _ in range(5):
            await asyncio.sleep(0)
    finally:
        await tester.stop()
