# Frontend (Member 3)

## 1. Structure
The frontend is plain HTML, CSS and JavaScript with no framework. Flask serves it from the same address as the API.

| File | Role |
|---|---|
| `frontend/index.html` | Page structure: text area, **Check Grammar** and **Clear** buttons, status line, results section |
| `frontend/style.css` | Layout and colours; below 640 px the two panels stack vertically |
| `frontend/script.js` | Sends the request, validates the response, and builds the results |

The start page, with the text area and the **Check Grammar** and **Clear** buttons:

![Start page](screenshots/01_home.png)

## 2. What the user sees
Each sentence gets its own card:

- **Original** (red panel) and **Corrected** (green panel), side by side.
- The exact wrong words are struck through in red, and their replacements are marked in green. The positions come from the character offsets in the API's `edits` list, so the right occurrence of a short word such as *a* is marked.
- Every error is listed with its change (`go → goes`), its category and an explanation.
- A correct sentence shows "No errors found" and is displayed unchanged.

![Errors corrected](screenshots/02_errors_corrected.png)
![Correct sentences](screenshots/03_correct_sentences.png)

## 3. Error handling
| Situation | What the user sees |
|---|---|
| Empty input | "Enter some text to check." No request is sent. |
| Backend not running | "Cannot reach the backend. Check that the Flask server is running, then try again." |
| Response is not JSON, or has the wrong structure | "The server sent an invalid response." |
| Backend returns an error (400, 413, 500, 503) | The message from the backend |

Old results are hidden when a new check starts, so they are never shown next to an error message. **Clear** also cancels a request in progress. User text is inserted as plain text and never as HTML, so typed tags cannot run as code.

![Empty input](screenshots/04_empty_input.png)
![Invalid response](screenshots/05_invalid_response.png)
![Backend offline](screenshots/06_backend_offline.png)

## 4. Testing
Each state above was tested in Google Chrome, along with a 375 px wide phone layout, text containing emoji and HTML tags, and clearing during a request. The page never reloaded and no JavaScript errors occurred. The invalid response was simulated; for the offline case the Flask server was actually stopped.
