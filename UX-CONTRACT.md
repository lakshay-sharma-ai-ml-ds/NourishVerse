# UI behavior

Stage cards link to separate registration and sign-in pages. The API checks the
session and profile authorization independently of the UI. Navigation is
link-based with addressable screens. Each stage uses different records and entry
points. Controls use native semantics and visible keyboard focus. Native date
and select controls follow the operating system. Inline request status is
announced in a live region. Sensitive form content stays out of URL state.
Server requests happen on explicit actions and never on background polling.
