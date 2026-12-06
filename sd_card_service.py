
import shutil
import http.server
import json
import os
from urllib.parse import urlparse, parse_qs

SD_PATH = "/sdcard"
PORT = 8000


def get_safe_path(name):
    """Resolve a relative SD-card path without allowing path traversal."""
    if not name or not name.strip():
        raise ValueError("A filename or folder name is required")

    if "\x00" in name or "\\" in name:
        raise ValueError("Invalid path")

    if os.path.isabs(name):
        raise ValueError("Absolute paths are not allowed")

    base = os.path.realpath(SD_PATH)
    target = os.path.realpath(os.path.join(base, name))

    if os.path.commonpath([base, target]) != base:
        raise ValueError("Path is outside the SD card")

    return target


class SDCardHandler(http.server.BaseHTTPRequestHandler):

    def send_json(self, data, status=200):
        body = json.dumps(data).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def get_name(self, query):
        values = parse_qs(query).get("name", [])
        return values[0] if values else ""

    # ==========================================
    # GET: STATUS, STORAGE, LIST, READ
    # ==========================================

    def do_GET(self):
        parsed = urlparse(self.path)
        endpoint = parsed.path.strip("/")
        name = self.get_name(parsed.query)

        try:

            # SD card status
            if endpoint == "status":
                self.send_json({
                    "sd_path": SD_PATH,
                    "exists": os.path.isdir(SD_PATH),
                    "writable": os.access(SD_PATH, os.W_OK),
                })
                return

            # SD card storage information
            if endpoint == "storage":
                usage = shutil.disk_usage(SD_PATH)

                total_bytes = usage.total
                free_bytes = usage.free
                used_bytes = total_bytes - free_bytes

                used_percent = (
                    (used_bytes / total_bytes) * 100
                    if total_bytes > 0
                    else 0
                )

                self.send_json({
                    "success": True,
                    "total_bytes": total_bytes,
                    "used_bytes": used_bytes,
                    "free_bytes": free_bytes,
                    "used_percent": round(used_percent, 2),
                })
                return

            # List files and folders
            if endpoint == "list":
                folder = get_safe_path(name) if name else SD_PATH

                if not os.path.isdir(folder):
                    self.send_json({
                        "error": "Folder not found"
                    }, 404)
                    return

                entries = sorted(os.listdir(folder))
                self.send_json(entries)
                return

            # Read file
            if endpoint == "read":
                file_path = get_safe_path(name)

                if not os.path.isfile(file_path):
                    self.send_json({
                        "error": "File not found"
                    }, 404)
                    return

                with open(file_path, "rb") as file:
                    data = file.read()

                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    "application/octet-stream"
                )
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            # Unknown endpoint
            self.send_json({
                "error": "Unknown endpoint"
            }, 404)

        except Exception as error:
            print(f"GET error: {error}")
            self.send_json({
                "error": str(error)
            }, 400)

    # ==========================================
    # POST: CREATE FOLDER, WRITE FILE
    # ==========================================

    def do_POST(self):
        parsed = urlparse(self.path)
        endpoint = parsed.path.strip("/")
        name = self.get_name(parsed.query)

        try:

            # Create folder
            if endpoint == "mkdir":
                folder_path = get_safe_path(name)

                os.makedirs(folder_path, exist_ok=True)

                self.send_json({
                    "success": True,
                    "folder": name,
                })
                return

            # Write file
            if endpoint == "write":
                file_path = get_safe_path(name)

                # Create parent folders when necessary
                parent = os.path.dirname(file_path)
                os.makedirs(parent, exist_ok=True)

                size = int(self.headers.get("Content-Length", 0))
                data = self.rfile.read(size)

                with open(file_path, "wb") as file:
                    file.write(data)

                saved_size = os.path.getsize(file_path)

                self.send_json({
                    "success": saved_size == len(data),
                    "size": saved_size,
                })
                return

            # Unknown endpoint
            self.send_json({
                "error": "Unknown endpoint"
            }, 404)

        except Exception as error:
            print(f"POST error: {error}")
            self.send_json({
                "success": False,
                "error": str(error)
            }, 400)

    # ==========================================
    # DELETE: FILE OR EMPTY FOLDER
    # ==========================================

    def do_DELETE(self):
        parsed = urlparse(self.path)
        endpoint = parsed.path.strip("/")
        name = self.get_name(parsed.query)

        try:
            target = get_safe_path(name)

            # Delete a file
            if endpoint == "delete":
                if not os.path.isfile(target):
                    self.send_json({
                        "success": False,
                        "error": "File not found",
                    }, 404)
                    return

                os.remove(target)

                self.send_json({
                    "success": True
                })
                return

            # Delete an empty folder
            if endpoint == "rmdir":

                # Protect SD card root
                if os.path.realpath(target) == os.path.realpath(SD_PATH):
                    self.send_json({
                        "success": False,
                        "error": "Cannot delete SD card root",
                    }, 403)
                    return

                if not os.path.isdir(target):
                    self.send_json({
                        "success": False,
                        "error": "Folder not found",
                    }, 404)
                    return

                os.rmdir(target)

                self.send_json({
                    "success": True
                })
                return

            # Unknown endpoint
            self.send_json({
                "success": False,
                "error": "Unknown endpoint",
            }, 404)

        except OSError as error:
            print(f"DELETE error: {error}")
            self.send_json({
                "success": False,
                "error": str(error),
            }, 409)

        except Exception as error:
            print(f"DELETE error: {error}")
            self.send_json({
                "success": False,
                "error": str(error),
            }, 400)

    # ==========================================
    # LOGGING
    # ==========================================

    def log_message(self, format, *args):
        print("SD Service:", format % args)


# ==========================================
# START SERVICE
# ==========================================

if __name__ == "__main__":

    if not os.path.isdir(SD_PATH):
        raise RuntimeError(
            f"SD card folder not found: {SD_PATH}"
        )

    print(f"SD Card Service starting on port {PORT}")
    print(f"SD card location: {SD_PATH}")

    server = http.server.ThreadingHTTPServer(
        ("0.0.0.0", PORT),
        SDCardHandler,
    )

    server.serve_forever()
