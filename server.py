import shutil
import platform
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("homelab-tools")

@mcp.tool()
def get_disk_usage(path: str = "/") -> str:
	"""Returns total, used, and free disk space in GB for a given path."""
	total, used, free = shutil.disk_usage(path)
	gb = 1024 ** 3
	return (
		f"Path: {path} | "
		f"Total: {total / gb:.1f} GB |"
		f"Used: {used / gb:.1f} GB |"
		f"Free: {free / gb:.1f} GB |"
	)

@mcp.tool()
def get_system_info() -> str:
	"""Returns basic OS, Linux Distribution, and machine architecture details for the host."""
	os_info = platform.freedesktop_os_release()
	distro = os_info.get("PRETTY_NAME", platform.system())
	return f"OS: {distro} | Kernel: {platform.release()} | Arch: {platform.machine()}"

@mcp.tool()
def calculate_roi(revenue: float, cost: float) -> str:
	"""Calculates net profit and ROI percentage given revenue and cost."""
	if cost == 0:
		return "Error: Cost cannot be zero."
	profit = revenue - cost
	roi = (profit / cost) * 100
	return f"Net Profit: ${profit:,.2f} | ROI: {roi:.1f}%"

if __name__ == "__main__":
	mcp.run()
