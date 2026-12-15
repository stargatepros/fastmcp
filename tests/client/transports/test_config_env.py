"""Scalar `env` values in an MCP config reach the subprocess as strings."""

import pytest
from mcp import StdioServerParameters

from fastmcp.client.transports import StdioTransport
from fastmcp.mcp_config import MCPConfig, StdioMCPServer


def test_scalar_values_are_stringified() -> None:
    """Desktop clients stringify env values, so FastMCP must accept them.

    A config written as ``{"PORT": 8080, "DEBUG": true}`` works in Claude
    Desktop and Cursor. It must also work here instead of failing at connect
    time in the SDK's ``StdioServerParameters``, which requires
    ``dict[str, str]``.
    """
    config = {
        "mcpServers": {
            "env_server": {
                "command": "echo",
                "env": {"PORT": 8080, "DEBUG": True, "RATIO": 1.5, "NAME": "x"},
            }
        }
    }

    server = MCPConfig.from_dict(config).mcpServers["env_server"]
    assert isinstance(server, StdioMCPServer)
    assert server.env == {
        "PORT": "8080",
        "DEBUG": "true",
        "RATIO": "1.5",
        "NAME": "x",
    }

    transport = server.to_transport()
    assert isinstance(transport, StdioTransport)
    assert transport.env == server.env

    # The SDK's model is what the client actually hands the subprocess.
    StdioServerParameters(command=transport.command, env=transport.env)


def test_nested_values_fail_at_load() -> None:
    """A nested value has no string form, so it fails at load, not at connect."""
    config = {
        "mcpServers": {
            "env_server": {"command": "echo", "env": {"NESTED": {"a": 1}}},
        }
    }

    with pytest.raises(ValueError, match="NESTED"):
        MCPConfig.from_dict(config)


def test_empty_and_missing_env_are_unchanged() -> None:
    """An empty string is a value; an entry without `env` still loads."""
    config = {
        "mcpServers": {
            "with_empty": {"command": "echo", "env": {"EMPTY": ""}},
            "without_env": {"command": "echo"},
        }
    }

    servers = MCPConfig.from_dict(config).mcpServers
    with_empty = servers["with_empty"]
    without_env = servers["without_env"]
    assert isinstance(with_empty, StdioMCPServer)
    assert isinstance(without_env, StdioMCPServer)
    assert with_empty.env == {"EMPTY": ""}
    assert without_env.env == {}


def test_non_string_keys_are_stringified() -> None:
    """A JSON key is always text, but a YAML or programmatic source can differ."""
    config = {"mcpServers": {"env_server": {"command": "echo", "env": {1: "a"}}}}

    server = MCPConfig.from_dict(config).mcpServers["env_server"]
    assert isinstance(server, StdioMCPServer)
    assert server.env == {"1": "a"}


@pytest.mark.parametrize("value", [None, [1, 2], {"a": 1}, {"a": {"b": 1}}])
def test_values_without_a_string_form_fail_at_load(value: object) -> None:
    """No value here has a sensible string form, so loading names the key."""
    config = {
        "mcpServers": {"env_server": {"command": "echo", "env": {"OUTER": value}}}
    }

    with pytest.raises(ValueError, match="OUTER"):
        MCPConfig.from_dict(config)
