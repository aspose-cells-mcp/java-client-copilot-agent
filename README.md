# Aspose.Cells for Java — GitHub Copilot Client Agent

Use GitHub Copilot Chat to explore Aspose.Cells for Java with answers and Java examples grounded in your deployed MCP server's documentation and API tools.

This repository provides the **Aspose.Cells for Java MCP** custom agent and VS Code client configuration. Deploy the MCP server separately, then connect this client to its HTTP endpoint.

[Setup and troubleshooting](docs/setup.md) · [Showcase generation](showcase/README.md)

## Project family

These repositories work together to provide documentation-backed MCP services and a GitHub Copilot client for Aspose.Cells for Java. The shared engine is maintained under **aspose-core-mcp**; the Cells/Java components are maintained under **aspose-cells-mcp**.

| Repository | Responsibility |
| --- | --- |
| [context-engine](https://github.com/aspose-core-mcp/context-engine) | Shared documentation ingestion, indexing, retrieval, and MCP infrastructure |
| [java-plugin](https://github.com/aspose-cells-mcp/java-plugin) | Aspose.Cells for Java documentation/API extraction and retrieval profile |
| [java-server](https://github.com/aspose-cells-mcp/java-server) | Deployment helpers that combine pinned engine and plugin versions |
| [java-client-copilot-agent](https://github.com/aspose-cells-mcp/java-client-copilot-agent) **(this repository)** | GitHub Copilot agent, Java compilation checks, and example-answer showcase |

## Quick start

1. Install and deploy the MCP server using its repository instructions (link above). Obtain its full HTTP MCP endpoint URL (it ends in `/cells/java/mcp/v1/streamable-http`) and any authentication requirements.
2. Install VS Code with GitHub Copilot Chat access, and open `java-client-copilot-agent.code-workspace` from this repository.
3. Replace `https://YOUR_MCP_HOST/YOUR_MCP_ENDPOINT` in `.vscode/mcp.json` with the full HTTP endpoint URL supplied by your deployment. Run **MCP: List Servers**, select **cells-java**, and start it.
4. If your server requires authentication, complete the configuration described in [setup](docs/setup.md#authentication) before connecting.
5. Start a new Copilot chat and choose **Aspose.Cells for Java MCP** from the agent picker.
6. Ask, for example: **How to convert an Excel workbook to PDF using Aspose.Cells for Java?**

The agent queries the server for evidence, checks relevant APIs, and cites documentation returned by the tools. It can read saved tool responses in bounded chunks when a response is too large to display directly.

## What is included

- `.github/agents/aspose-cells-java-mcp.agent.md`: custom agent scope, retrieval, and response-reading workflow.
- `.github/copilot-instructions.md`: shared evidence and answer guidance, including Java-specific API conventions (`com.aspose.cells` `Color`/`Font`, `int` format constants, documentation `dataDir` fragments).
- `examples/`: pinned Maven compilation project, Java build rules J0–J9, and error-correction examples.
- `.vscode/mcp.json`: HTTP connection configuration with an endpoint placeholder.
- `showcase/`: question runner with optional compilation/repair, a runtime check against the real jar, and concise showcase and metrics reports. See [generation instructions](showcase/README.md).

## Showcase

A published showcase run will follow once the question list is agreed. To generate your own run, see [generation instructions](showcase/README.md).

## Contributing

Include your VS Code version, selected model, and a minimal prompt when reporting a client issue. Remove credentials and private endpoint details from logs. Report server deployment or tool issues in the [MCP server repository](https://github.com/aspose-cells-mcp/java-server).

## Compile generated examples

Install a JDK 17 or newer and Maven 3.9 or newer to enable Copilot compilation checks. The custom agent reads the rules under `examples/`, writes each Java block into a separate scratch Maven project, and compiles it against Aspose.Cells for Java 26.12 with `--release 17` and lint warnings as errors. It can attempt two repairs after an initial compiler failure and reports the actual result. Allow the required edit/terminal permissions when prompted. See [build verification](examples/README.md) for manual commands and requirements.

## License

[MIT](LICENSE), copyright (c) 2001–2026 Aspose Pty Ltd.
