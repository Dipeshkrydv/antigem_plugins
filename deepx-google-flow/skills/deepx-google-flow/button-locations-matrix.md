# Google Flow UI Controls & Button Locations Matrix (Dec 2026)

| Control | Standard Mode Location | Agent Mode Location | DeepX Selector Strategy |
| --- | --- | --- | --- |
| **Add Media (`+`)** | Prompt toolbar (`button[aria-label="Add media menu"]`, `+` / `add` icon) | Prompt toolbar `Add` button | Matches `aria-label`, icon-stripped text (`Add` / `+`), or `mat-icon` (`add`, `add_circle`, `add_photo_alternate`) inside `flow-prompt-box` |
| **Upload Media Option** | Angular overlay menu after clicking `Add (+)` | Drag/drop or `Add` -> `Upload` | Searches `[role="menu"]`, `[role="listbox"]`, `[role="dialog"]`, `.cdk-overlay-container` with `<mat-icon>` stripped (`Upload media`, `Images`, `From device`) |
| **Prompt Box** | Main composer (`div.ProseMirror[contenteditable="true"]` outside side panel) | Agent panel composer or quick prompt box | `preferMain` excludes expanded Agent side panels in Standard Mode; scrolled `{ block: 'center' }` |
| **Generate / Send** | Bottom-right of prompt box (`arrow_forward` / `Send` / `Generate`) | Next to spark switch inside Agent prompt box | `submitInfo()` scrolls `{ block: 'center' }`, dispatches trusted tap -> `clickSubmit()` -> `pressEnter()` |
| **Agent Spark Switch** | Inside prompt box next to Send | Inside prompt box next to Send (active) | Toggled reliably via `deepx_flow_agent_toggle`, closing Agent side panels before switching off |
| **Settings** | `Settings trigger` near prompt box / pill | Options icon (`tune`) inside Agent prompt bar -> opens Agent Settings panel | Agent `configure()` explicitly excludes `button.settings-trigger-button` |

Diagnostic tools:
- `flow_get_ui_diagnostics`: Inspects viewport profile (`desktop`, `mobile`, `desktop-in-phone`), live controls, and quota banners.
- `flow_highlight_controls`: Draws temporary color outlines (`Add (+)` amber, `Prompt Box` blue, `Generate` emerald) for 3 seconds.
