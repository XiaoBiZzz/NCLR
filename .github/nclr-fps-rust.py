import os
import pathlib
import sys

hz = pathlib.Path(os.environ["HORIZON_DIR"])


def sub(path, old, new, label):
    p = pathlib.Path(path)
    s = p.read_text()
    assert s.count(old) == 1, "%s: %d matches" % (label, s.count(old))
    p.write_text(s.replace(old, new))
    print("patched", label)


LIMIT_OLD = """        let limit = self
            .settings
            .horizon
            .battery_limit(limit, self.title.is_none(), self.focused);"""

LIMIT_NEW = """        let limit = self
            .settings
            .horizon
            .battery_limit(limit, self.title.is_none(), self.focused);
        {
            use std::sync::atomic::{AtomicI32, Ordering};
            static LAST_LIMIT: AtomicI32 = AtomicI32::new(-1);
            if LAST_LIMIT.swap(limit, Ordering::Relaxed) != limit {
                log::warn!(
                    "NCLR fps limit {limit}: max_fps={} focused={} iconified={} afk_ms={} has_level={} has_screen={} inactivity={:?}",
                    self.settings.max_fps,
                    context.focused,
                    context.iconified,
                    context.now_ms - context.latest_input_ms,
                    context.has_level,
                    context.has_screen,
                    context.inactivity
                );
            }
        }"""

FOCUS_OLD = """                WindowEvent::Focused(focused) => {
                    self.focused = focused;
                    self.focus_lost = (!focused).then(Instant::now);"""

FOCUS_NEW = """                WindowEvent::Focused(focused) => {
                    self.focused = focused;
                    self.focus_lost = (!focused).then(Instant::now);
                    if focused {
                        self.limiter = horizon_client::window::FramerateLimiter::new(0);
                    }"""

sub(
    hz / "crates/horizon-client/src/game/interface/options.rs",
    LIMIT_OLD,
    LIMIT_NEW,
    "fps limit log",
)
sub(hz / "crates/horizon-client/src/game.rs", FOCUS_OLD, FOCUS_NEW, "limiter reset")
print("rust patches applied")
