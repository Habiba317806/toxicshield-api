"""Privacy policy and data deletion pages required by Meta to switch the app to Live mode."""
import html

from app import config

_STYLE = """
<style>
  :root { color-scheme: light dark; --fg: #1d1d1f; --bg: #ffffff; --muted: #555; --line: #ddd; }
  @media (prefers-color-scheme: dark) { :root { --fg: #ececec; --bg: #16161a; --muted: #aaa; --line: #333; } }
  body { margin: 0; background: var(--bg); color: var(--fg);
         font: 16px/1.6 system-ui, -apple-system, "Segoe UI", sans-serif; }
  main { max-width: 720px; margin: 0 auto; padding: 32px 16px 64px; }
  h1 { font-size: 1.8rem; margin-bottom: .2rem; }
  h2 { font-size: 1.15rem; margin-top: 2rem; border-top: 1px solid var(--line); padding-top: 1rem; }
  .muted { color: var(--muted); }
</style>
"""


def _contact() -> str:
    email = config.CONTACT_EMAIL
    if not email:
        return "the Page administrator through the ToxicShield Facebook Page"
    e = html.escape(email)
    return f'<a href="mailto:{e}">{e}</a>'


def _page(title: str, body: str) -> str:
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width, initial-scale=1'>"
            f"<title>{title}</title>{_STYLE}</head><body><main>{body}</main></body></html>")


# Used by other simple server pages (e.g. the Facebook login result page)
simple_page = _page


def privacy_policy() -> str:
    return _page("ToxicShield Privacy Policy", f"""
<h1>ToxicShield Privacy Policy</h1>
<p class="muted">Last updated: {config.POLICY_DATE}</p>

<p>ToxicShield is a student project that automatically detects hateful or abusive comments on
Facebook Pages managed by its owner, and hides them. This policy explains what data it handles.</p>

<h2>What data we receive</h2>
<p>When someone comments on a Facebook Page connected to ToxicShield, Facebook sends us the comment
text, the comment ID, the post ID, and the commenter's public name.</p>

<h2>How we use it</h2>
<ul>
  <li>The comment text is analysed by our machine-learning model to decide whether it is toxic
      (for example a threat, vulgar language, or religious, ethnic or body-shaming abuse).</li>
  <li>If it is toxic, we ask Facebook to <strong>hide</strong> the comment on that Page.</li>
  <li>A short moderation log (comment ID, text, model result and action) is kept so the Page
      owner can review mistakes.</li>
</ul>

<h2>What we do not do</h2>
<ul>
  <li>We do not sell, rent or share data with anyone.</li>
  <li>We do not use the data for advertising or to build profiles of people.</li>
  <li>We do not read private messages, and we only act on Pages whose owner connected ToxicShield.</li>
</ul>

<h2>How long we keep it</h2>
<p>The moderation log is kept in the server's memory and temporary files only. It is erased whenever
the service restarts, which normally happens at least once a day. No permanent database is used.</p>

<h2>Your choices and deletion</h2>
<p>You can ask us to delete any data about you. See our
<a href="/data-deletion">data deletion instructions</a>.</p>

<h2>Contact</h2>
<p>Questions about this policy: {_contact()}.</p>
""")


def data_deletion() -> str:
    return _page("ToxicShield Data Deletion", f"""
<h1>ToxicShield Data Deletion Instructions</h1>
<p class="muted">Last updated: {config.POLICY_DATE}</p>

<p>ToxicShield does not keep a permanent copy of your data: comment information is held only in a
temporary log that is erased whenever the service restarts (normally at least once a day).</p>

<h2>To have your data deleted sooner</h2>
<ol>
  <li>Contact {_contact()}.</li>
  <li>Write "Data deletion request" and include the Facebook Page and, if you know it, the comment
      you are asking about.</li>
  <li>We will delete any matching data within 30 days and confirm by reply.</li>
</ol>

<h2>Removing ToxicShield from your account</h2>
<p>On Facebook, go to <strong>Settings &amp; privacy → Settings → Business integrations</strong>
(or <strong>Apps and websites</strong>), find ToxicShield and click <strong>Remove</strong>.
After that ToxicShield receives no further data from your account or Pages.</p>
""")
