# try_info.py
# A manual test of the two information tools: room types and services.
# It needs no internet and no AI: it calls run_tool directly, the same way
# main.py does when the AI asks for a tool.
# It only reads data, so it is safe to run at any time.

from database import init_db
from tools import TOOL_SCHEMAS, run_tool

init_db()

# Expected: the four room types (Single, Double, Family, Suite), each with its
# lowest price, its capacity and how many rooms of that type exist
print("1.", run_tool("get_room_types", "{}"))
# Expected: the five services plus the check-in and check-out times
print("2.", run_tool("get_services", "{}"))
# Expected: the same result as line 2. An empty input must work too, because
# the AI sometimes sends no arguments for tools that don't need any.
print("3.", run_tool("get_services", ""))
# Expected: 4, the number of tools described to the AI
print("4.", len(TOOL_SCHEMAS), "tools described")