import pathlib
import sys

root = pathlib.Path(sys.argv[1])


def sub(path, old, new, label):
    p = pathlib.Path(path)
    s = p.read_text()
    assert s.count(old) == 1, "%s: %d matches" % (label, s.count(old))
    p.write_text(s.replace(old, new))
    print("patched", label)


CADENCE_OLD = """@implementation NCLRDisplayCadence
- (void)displayTick:(CADisplayLink *)link {
    // Keep the iOS display cadence request active. Metal presents via VSync.
    (void)link;
}
@end"""

CADENCE_NEW = """static NCLRDisplayCadence *NCLRGameCadenceTarget = nil;
static CADisplayLink *NCLRGameCadenceLink = nil;
static BOOL NCLRGameHighRefresh = NO;
static BOOL NCLRGameCadenceObserved = NO;

static void NCLRRestartGameCadence(void) {
    if (NCLRGameCadenceTarget == nil) return;
    [NCLRGameCadenceLink invalidate];
    CADisplayLink *link = [CADisplayLink displayLinkWithTarget:NCLRGameCadenceTarget
                                                      selector:@selector(displayTick:)];
    link.preferredFrameRateRange = NCLRGameHighRefresh ? CAFrameRateRangeMake(80, 120, 120)
                                                      : CAFrameRateRangeMake(30, 60, 60);
    [link addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];
    NCLRGameCadenceLink = link;
    NSLog(@"NCLR cadence re-armed at %@", NCLRGameHighRefresh ? @"120" : @"60");
}

static CADisplayLink *NCLRStartGameCadence(BOOL highRefresh) {
    NCLRGameCadenceTarget = [NCLRDisplayCadence new];
    NCLRGameHighRefresh = highRefresh;
    NCLRRestartGameCadence();
    if (!NCLRGameCadenceObserved) {
        NCLRGameCadenceObserved = YES;
        [NSNotificationCenter.defaultCenter addObserverForName:UIApplicationDidBecomeActiveNotification
                                                        object:nil
                                                         queue:NSOperationQueue.mainQueue
                                                    usingBlock:^(__unused NSNotification *anote) {
            NCLRRestartGameCadence();
        }];
    }
    return NCLRGameCadenceLink;
}

@implementation NCLRDisplayCadence
- (void)displayTick:(CADisplayLink *)link {
    // Keep the iOS display cadence request active. Metal presents via VSync.
    (void)link;
}
@end"""

CREATE_OLD = """    NCLRDisplayCadence *cadence = [NCLRDisplayCadence new];
    CADisplayLink *display = [CADisplayLink displayLinkWithTarget:cadence selector:@selector(displayTick:)];
    display.preferredFrameRateRange = highRefresh ? CAFrameRateRangeMake(80, 120, 120)
                                                 : CAFrameRateRangeMake(30, 60, 60);
    [display addToRunLoop:NSRunLoop.mainRunLoop forMode:NSRunLoopCommonModes];"""

sub(root / "ios/main_l1.m", CADENCE_OLD, CADENCE_NEW, "cadence helper")
sub(root / "ios/main_l1.m", CREATE_OLD,
    "    CADisplayLink *display = NCLRStartGameCadence(highRefresh);", "cadence start")
print("objc patches applied")
