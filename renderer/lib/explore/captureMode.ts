/**
 * Capture-safe UI config (spec sections 56-58). No export pipeline exists
 * yet — this only defines what "capture mode" hides so a future V8
 * screenshot/video pipeline has a stable contract to target.
 */
export interface CaptureModeConfig {
  hideDevControls: boolean;
  hideToolbar: boolean;
  hideSelectionBorders: boolean;
  showBranding: boolean;
  showHeadline: boolean;
}

export const CAPTURE_MODE_ON: CaptureModeConfig = {
  hideDevControls: true,
  hideToolbar: true,
  hideSelectionBorders: true,
  showBranding: true,
  showHeadline: true,
};

export const CAPTURE_MODE_OFF: CaptureModeConfig = {
  hideDevControls: false,
  hideToolbar: false,
  hideSelectionBorders: false,
  showBranding: true,
  showHeadline: true,
};

export function captureModeConfig(active: boolean): CaptureModeConfig {
  return active ? CAPTURE_MODE_ON : CAPTURE_MODE_OFF;
}
