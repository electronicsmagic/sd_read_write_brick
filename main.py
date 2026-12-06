
from arduino.app_utils import App

from sd_read_write_brick import (
    get_status,
    create_folder,
    list_files,
    write_file,
    read_file,
    delete_file,
    delete_folder,
)


def test_sd_card():

    print("\n========== SD FOLDER TEST ==========")

    # Check SD card
    status = get_status()
    print("SD card status:", status)

    if not status.get("exists") or not status.get("writable"):
        print("ERROR: SD card is not available")
        return

    print("SD card detected!")

    # Create folder
    folder = "SD_Brick_Test"

    if create_folder(folder):
        print("Folder created successfully")
    else:
        print("ERROR: Could not create folder")
        return

    # Write file inside folder
    filename = folder + "/hello.txt"
    message = b"Hello from Arduino UNO Q SD Brick with folder support!"

    if write_file(filename, message):
        print("File written successfully")
    else:
        print("ERROR: Could not write file")
        return

    # Read file
    content = read_file(filename)

    print("File contents:", content.decode("utf-8", errors="replace"))

    # List folder contents
    print("Folder contents:", list_files(folder))

    # Delete test file
    if delete_file(filename):
        print("Test file deleted successfully")

    print("========== FOLDER TEST COMPLETE ==========\n")

    # Delete folder 
    if delete_folder(folder):
        print("Test folder deleted successfully")
    else:
        print("ERROR: Could not delete test folder")
test_sd_card()

App.run()
