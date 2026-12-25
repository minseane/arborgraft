# Build an application people can use

Start with the task a user must finish on a real device. For a stock-counting app, the important question is whether someone can enter a count, notice an invalid row, correct it and recover after closing the window.

## Prototype the difficult interaction

Use realistic values, long labels, a narrow viewport and a keyboard. Show the user how the app handles an empty list, a slow load, an error, a partial result and a completed save. Make disabled actions explain themselves. Preserve unsaved input when an unrelated request fails.

| Situation | Behavior to check |
|---|---|
| Item `001` has a verified count of `0` | Display zero after save and reopen |
| Count is blank | Mark it as pending, with a route to correct it |
| Connection drops after save | Recheck the server state before resubmission |
| Two users edit the same record | Detect the newer revision and preserve both edits |
| Label wraps at 200% zoom | Keep actions visible and reachable by keyboard |

## Choose the storage boundary

For a desktop app, distinguish bundled resources from writable user data. Try a non-administrator account, a read-only install location and a data path containing spaces and accents. Verify the location after upgrading. Back up real data before an authorized schema change and exercise recovery on a copy.

For a web app, separate client validation from server authorization. Verify ownership on every read and write. Check an unauthenticated request and an attempt by one test account to read another's records in a controlled fixture. Keep secrets out of browser bundles, diagnostics and screenshots.

For offline operation, specify which edits persist locally, what the user sees before synchronization and how conflicts are resolved. A badge saying “saved” should distinguish local persistence from confirmation by the server.

## Inspect what the user sees

- Follow the primary task from a clean start using only documented steps. Confirm the resulting record on disk or through the authoritative read path.
- Use keyboard-only navigation. Check focus order, visible focus after a dialog closes, field labels, readable contrast and error messages independent of color.
- Review narrow and wide layouts, larger type, long translations and the actual light and dark themes. Inspect the rendered result for clipping and accidental scrolling.
- Test slow responses, repeated clicks, cancellation and a stale window. Confirm a late response cannot overwrite a newer action.
- Check loading and error states on the devices and browsers the user actually named. Separate verified platforms from planned support.

## Hand off a working build

Explain how to launch the application, where data lives and how to recover work. Test the packaged artifact outside the development directory. A passing component test cannot show whether a shortcut points to the wrong binary or static assets are missing.

Before distribution, review licenses, personal data in examples, default permissions and diagnostics. Arrange independent review for major storage or access changes. Deployment requires a separate decision about the destination and the exact build.

Try a first visit with no saved records. Give one obvious way to start. A filtered list with no matches should offer a reset. A failed load should explain how to retry while keeping unsaved input. Follow the edited record by its full key and source through save, export and reopen. Check companion resources in the packaged build too.
