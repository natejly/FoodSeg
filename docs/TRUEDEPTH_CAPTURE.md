# Front-camera (TrueDepth) capture mode

Status: written without access to Xcode. Nothing here has been compiled or run. See "Unverified API calls" at the end.

The capture app (`capture-app/`) has two scan modes, chosen with the picker at the top of the Scan screen:

| | Rear LiDAR (existing) | Front TrueDepth (new) |
|---|---|---|
| Capture API | ARKit world tracking | AVFoundation (`AVCaptureDataOutputSynchronizer`) |
| Colour | rear camera | front camera |
| Depth | LiDAR `sceneDepth`, 256x192 | TrueDepth structured light, resolution chosen at runtime (largest the device offers; typically 640x480) |
| Poses | ARKit camera-to-world per frame | none; estimated offline |
| Extra | smoothed depth, confidence | IMU log (`imu.jsonl`) |
| Code | `ScanRecorder.swift`, `FrameWriter.swift` | `FrontScanRecorder.swift`, `FrontScanWriter.swift` |

ARKit has no world tracking with the front camera (face tracking needs a face), hence AVFoundation.
**The AVFoundation mode (mode picker, "Front TrueDepth") is the supported front-camera mode.** The older Settings
option "TrueDepth (front, ARKit face tracking, legacy)" is a different path (ARKit face tracking, identity poses,
RGB from the ARKit video format, a copy of depth in `smooth_depth/`, trackingState forced to `normal`). It is kept,
labelled legacy in the UI, and only applies in rear mode; it now also writes `sensor: "truedepth_front"`,
`pose_source: "none"`, `capture_api: "arkit"` in meta.json. Prefer the new mode for new data.

## Scan folder (front mode)

```
Documents/scans/<yyyyMMdd_HHmmss>_<name>/
  meta.json
  frames.jsonl            one JSON object per saved frame
  imu.jsonl               one JSON object per CoreMotion sample (~100 Hz)
  rgb/000000.jpg          colour, JPEG q0.92, sRGB
  depth/000000.f32        float32 little-endian metres, row-major, depthHeight x depthWidth
```

There is no `smooth_depth/` and no `conf/` (TrueDepth has neither). The scan list, zip and upload flow
only look at the folder and work unchanged.

### Image and depth conventions

- Unit: metres. Invalid depth is written as `0` (the sensor reports NaN/holes; NaN, inf and values <= 0 all become 0).
  Valid samples are strictly > 0. `validDepthPixels` in each frame record counts them.
- Raw vs filtered: `depth/` is the raw stream (`isFilteringEnabled = false`) by default. One
  `AVCaptureDepthDataOutput` cannot deliver filtered and unfiltered depth at once, so filtering is a
  user toggle (Settings, "Filter TrueDepth depth"). The value used is stored in `meta.json` at
  `depth.filtering_enabled` and per frame as `depthFiltered`. No second stream is faked.
- If the device offers only disparity or Float16 formats, depth is converted with
  `AVDepthData.converting(toDepthDataType: kCVPixelFormatType_DepthFloat32)`; the delivered type is in
  `depth.delivered_pixel_format` and per-frame `depthDeliveredType`. The saved type is always float32 metres.
- Orientation: both data connections are set to `isVideoMirrored = false` (with automatic mirroring
  adjustment off) and no rotation is applied. Colour and depth are therefore both in the sensor's native,
  unmirrored orientation, which is what the intrinsics describe. The on-screen preview IS mirrored (the
  front-camera default); the saved pixels are not. Recorded as `image.orientation`/`image.mirrored` and
  `depth.orientation`/`depth.mirrored` (the mirrored flags are read back from the connections).
- Sizes are whatever the device reports: `image.width/height`, `depth.width/height` (also per frame).
  Do not assume 640x480 or that colour and depth have the same size; they normally cover the same 4:3 field of view.
  Format choice: highest depth resolution, ties go to DepthFloat32, then 4:3 colour, then the colour size
  closest to (not above) 1920x1440.
- Frame rate: the camera is run at the depth format's maximum rate (limited by the colour format).
  `requested_fps` is the configured rate; `actual_fps` (finish) is measured from first/last frame timestamps.

### meta.json

Top level (all in one JSON object, keys sorted):

| key | meaning |
|---|---|
| `formatVersion`, `app`, `device`, `systemVersion`, `startedAt`, `finishedAt`, `savedFrames` | as the rear format |
| `sensor` | `"truedepth_front"` (rear writes `"lidar_rear"`) |
| `pose_source` | `"none"` (rear: `"arkit"`) |
| `transform_is_placeholder` | `true`: frames.jsonl `transform` is an identity placeholder, not a pose |
| `transform_note` | text explaining the above |
| `capture_api` | `"avfoundation"` |
| `depthSource`, `poseSource` | legacy keys kept for the Python loader: `"truedepth"`, `"none"` |
| `rgbFormat`, `depthFormat` | human-readable descriptions |
| `image` | `width, height, orientation, mirrored` |
| `depth` | `width, height, delivered_pixel_format, saved_pixel_format, unit, invalid_value (0), orientation, mirrored, filtering_enabled, filtering_note` |
| `requested_fps`, `actual_fps`, `first_frame_timestamp`, `last_frame_timestamp`, `duration_s` | rate and span (`actual_fps` only if >= 2 frames) |
| `requested_max_duration_s`, `stop_reason` | `user_stop`, `auto_stop_duration`, `session_interrupted`, `session_runtime_error`, `session_stopped` |
| `dropped_frames` | `{backpressure, sensor_or_unsynchronised, no_calibration}`. `no_calibration`: the frame had no usable `AVCameraCalibrationData` (nil or non-finite), so it was skipped instead of writing intrinsics the loader cannot use. `backpressure`: writer was behind, frame discarded. `sensor_or_unsynchronised`: the synchronizer reported a dropped buffer or one stream had no data for that timestamp. Frames skipped before recording starts are not counted. |
| `working_range_m` | `[lo, hi]`, PROVISIONAL, only drives cues |
| `countdown_s` | countdown length |
| `calibration` | constant calibration, written from the first frame, see below |
| `distortion_tables_constant` | false if any later frame's tables or distortion centre differed (then those frames carry their own tables) |
| `imu` | `file, requested_hz, available, reference_frame ("xArbitraryZVertical"), units, samples, first_timestamp, last_timestamp` |
| `clock` | clock description and start probes, see "Clock basis" |

`meta.calibration`: `lens_distortion_lookup_table`, `inverse_lens_distortion_lookup_table` (float32 arrays as
delivered by `AVCameraCalibrationData`), `lens_distortion_center` `[x, y]` (px, in reference-dimension pixels),
`intrinsic_matrix_reference_dimensions` `[w, h]`, `pixel_size_mm`, `distortion_tables_constant`.

### frames.jsonl (one line per saved frame)

Field names are camelCase to match the rear format and the Python loader.

| field | meaning |
|---|---|
| `index` | frame index, equals the file stem |
| `timestamp` | colour `CMSampleBuffer` presentation time, seconds, host-time clock |
| `depthTimestamp` | synchronized depth timestamp, seconds, same clock (equal to or very close to `timestamp`) |
| `systemUptimeAtReceipt` | `ProcessInfo.systemUptime` when the callback ran (diagnostic, includes pipeline latency) |
| `trackingState` | always `"none"` |
| `transform` | 4x4 identity, nested as 4 rows of 4 (same convention as the rear mode). A PLACEHOLDER, not a pose; poses are estimated offline |
| `transform_is_placeholder` | always `true` |
| `imageWidth`, `imageHeight`, `depthWidth`, `depthHeight` | sizes of the saved files |
| `validDepthPixels` | count of depth samples > 0 |
| `depthAccuracy` | `"absolute"` or `"relative"` (`AVDepthData.depthDataAccuracy`) |
| `depthQuality` | `"high"`, `"low"` (`depthDataQuality`) |
| `depthFiltered` | `AVDepthData.isDepthDataFiltered` |
| `depthDeliveredType` | FourCC of the delivered depth type before conversion |
| `exposureDuration` (s), `exposureOffset` (EV), `iso` | read from the device at callback time |
| `intrinsics` | 3x3 row-major, intrinsic matrix scaled to the saved colour image (`K` scaled by `imageWidth/refWidth`, `imageHeight/refHeight`). Same meaning as the rear field, so the loader's `diag(dw/rw, dh/rh) @ K` gives depth intrinsics when colour and depth share a field of view. Never null: frames without calibration are not written (see `no_calibration`). A field-of-view guess from the device format was deliberately not used as a fallback. |
| `intrinsicMatrix` | raw 3x3 row-major, in `intrinsicMatrixReferenceDimensions` pixels |
| `intrinsicMatrixReferenceDimensions` | `[w, h]` |
| `pixelSize` | millimetres |
| `lensDistortionCenter` | `[x, y]` in reference-dimension pixels |
| `extrinsicMatrix` | 3x4 row-major `[R | t]` exactly as delivered by `AVCameraCalibrationData.extrinsicMatrix` (units as delivered; Apple documents translation in millimetres, not verified here) |
| `lensDistortionLookupTable`, `inverseLensDistortionLookupTable` | present only if they differ from `meta.calibration` |

### imu.jsonl

One line per `CMDeviceMotion` sample, requested at 100 Hz (`deviceMotionUpdateInterval = 0.01`;
the achieved count is `meta.imu.samples`), reference frame `xArbitraryZVertical`:

| field | meaning |
|---|---|
| `timestamp` | `CMDeviceMotion.timestamp`, seconds, raw |
| `receivedAt` | `ProcessInfo.systemUptime` when the handler ran, raw (diagnostic) |
| `attitude` | quaternion `[x, y, z, w]` |
| `rotationRate` | `[x, y, z]`, rad/s, device axes |
| `userAcceleration` | `[x, y, z]`, g, gravity removed |
| `gravity` | `[x, y, z]`, g |

Device axes are the iPhone/iPad body axes, not the front camera's optical frame. Mapping to the camera is
part of offline pose estimation (the front camera looks along the device's +Z screen normal, x/y convention to be checked).

### Clock basis

- Frame times: `CMSampleBufferGetPresentationTimeStamp`, seconds. For a capture session this is the host-time clock
  (`CMClockGetHostTimeClock()`, mach absolute time).
- IMU times: `CMDeviceMotion.timestamp`, seconds since device boot, the same mach time base.
- Both are stored raw. No offset is applied, so frame and IMU timestamps can be compared directly.
  `meta.clock.host_time_at_start_s` (`CMClockGetTime(CMClockGetHostTimeClock())`) and
  `meta.clock.system_uptime_at_start_s` (`ProcessInfo.systemUptime`) are sampled together at record start;
  if they differ by more than a few ms the bases do not agree on that device and the difference is the
  offset to apply offline. `receivedAt` fields allow estimating pipeline latency.

## Differences from the rear format

- `transform` is an identity placeholder (`transform_is_placeholder: true`) and `trackingState` is `"none"`; `meta.sensor/pose_source/capture_api` identify the mode.
- No `smooth_depth/`, no `conf/`; adds `imu.jsonl`.
- Depth size is device-dependent (not 256x192) and invalid depth is 0 (rear LiDAR also uses 0 for no return).
- Per-frame calibration extras (reference dimensions, pixel size, distortion, extrinsics, accuracy, quality).
- Rear scans now additionally carry `sensor: "lidar_rear"` and `pose_source: "arkit"` in meta.json; nothing else
  in the rear output changed.

### Loader compatibility (`pipeline/foodscan/loader.py`, read-only review)

For `poseSource == "none"` the loader (`Scan.__init__`) reads meta.json `poseSource` only (and `trackingFailure`
only on the non-"none" path), then for each frames.jsonl line requires `index`, `timestamp`, `trackingState`,
`intrinsics` (3x3), `transform` (4x4), `imageWidth`, `imageHeight`, `depthWidth`, `depthHeight`; it reads
`depth/NNNNNN.f32` as `<f4` reshaped to `(depthHeight, depthWidth)`. `conf/` is optional (`confidence()` returns
None when absent); `smooth_depth/` is read only when `smoothed=True` is requested. It then calls depth odometry
(`_use_odometry`) to produce poses.

The front output satisfies all of the above: every key present with the right shape, `transform` the identity,
`intrinsics` non-null, no `conf/`, no `smooth_depth/`.

Requirements the front scan still cannot meet:

- `Scan.good_frames()` keeps only frames with `trackingState == "normal"`, and `fuse.py`, `volume.py`, `run_meal.py`,
  `naming.py` and `refine_poses.py` all go through it. Front frames use `"none"` (by instruction), so those paths get
  zero frames. Either the loader must treat `"none"` as usable when `poseSource == "none"`, or this app would have to write
  `"normal"` (as the legacy ARKit face path does). Decision for Nate; not changed here.
- Odometry (`depth_odometry.refine_scan`) is untested against these scans: depth size, sparse/invalid depth as 0, and intrinsics
  derived with `diag(dw/rw, dh/rh) @ K` assume colour and depth cover the same field of view.
- Loader-side, unmodelled: `smooth_depth/` requests fail (no such files); the legacy path copied depth there.

On-device: `PointCloud.load` returns an empty cloud for scans whose meta has `transform_is_placeholder`, `poseSource == "none"`
or `pose_source == "none"`, and the detail screen shows a "no poses in front mode" note, so no misleading identity-stacked cloud.
Zip export and upload still work.

## Usability

The screen faces away from the user while the front camera looks at the plate.

1. Record starts a 3 s countdown (`FrontScanRecorder.countdownSeconds`) with a tick sound and light haptic per second
   and a large on-screen number. Recording then starts with a distinct start sound and a heavy haptic.
2. Range cues: the median of valid depth in the centre 20% x 20% window is compared with
   `FrontScanRecorder.provisionalWorkingRange` (0.15 - 0.50 m, PROVISIONAL, copied from the existing ARKit front path;
   not validated on plates). When outside the range for 0.5 s, the app speaks "Too close. Move back." or "Too far. Move closer."
   and fires a warning haptic, at most once per 2 s. Active during the countdown and while recording. The range does not
   filter saved data.
3. Auto-stop after a configurable duration (Settings, Stepper 5-300 s, default 30 s; stored in `UserDefaults`
   `frontMaxDuration`, recorded as `requested_max_duration_s`).
4. A full-screen tap target (any tap, with a "TAP ANYWHERE TO STOP" label) stops a recording or cancels the countdown.
   Stop plays a distinct end sound and haptic. Sounds are system sounds 1057 (tick), 1113 (start), 1114 (stop).

Device handling: the front option is disabled, with a reason, when `AVCaptureDevice.default(.builtInTrueDepthCamera, ...)`
is nil. A saved "front" choice on such a device falls back to rear. Devices without LiDAR can use front mode;
`UIRequiredDeviceCapabilities` still lists `arkit` (unchanged).

## Throughput

`alwaysDiscardsLateVideoFrames` and `alwaysDiscardsLateDepthData` are on, so the capture queue is never blocked.
Depth conversion and copy happen on the data queue; JPEG encoding and file writes run on a serial write queue with at most
3 frames in flight (each holds a camera buffer). Extra frames are discarded and counted in
`dropped_frames.backpressure`. IMU samples are buffered and flushed in 32 KB chunks from the CoreMotion queue.

## Build and run (on the Mac)

```
cd capture-app
xcodegen generate        # regenerates FoodScan.xcodeproj from project.yml (the two new files are also added to the committed pbxproj by hand)
open FoodScan.xcodeproj  # select your device, set the signing team, Run
```

TrueDepth needs a real device (iPhone with Face ID, or an iPad with Face ID); it does not exist in the simulator.
Grant camera and motion permissions at first launch. Expect compile fixes in the files listed below.
Pull scans from Files (On My iPhone > FoodScan > scans), Finder, or the in-app zip share.

First things to check on device: `meta.json` `depth.width/height` and `delivered_pixel_format`, that
`clock.host_time_at_start_s` and `clock.system_uptime_at_start_s` agree, that a frame's `rgb` and `depth` are
unmirrored and aligned (overlay depth on colour), `dropped_frames`, and `imu.samples` ~ 100 x duration.

## Unverified API calls (most likely compile or runtime issues)

Nothing was compiled. Highest risk first:

1. `AVCaptureDataOutputSynchronizer(dataOutputs:)`, `setDelegate(_:queue:)`, `AVCaptureSynchronizedDataCollection.synchronizedData(for:)`,
   casts to `AVCaptureSynchronizedSampleBufferData` / `AVCaptureSynchronizedDepthData`, and the properties `sampleBufferWasDropped`,
   `depthDataWasDropped`, `timestamp`.
2. Runtime: whether setting `connection.isVideoMirrored = false` on the `.depthData` connection (`depthOutput.connection(with: .depthData)`)
   is honoured, and whether `AVCameraCalibrationData` intrinsics are for the unmirrored image as assumed. Check by overlaying depth on colour.
3. Runtime: whether `AVDepthData.cameraCalibrationData` is non-nil on streamed `AVCaptureDepthDataOutput` data (if nil, every frame is skipped and counted as `no_calibration`, so the scan would be empty; a fallback would be `AVCaptureConnection.isCameraIntrinsicMatrixDeliveryEnabled` on the video connection).
4. Format selection: `AVCaptureDevice.Format.supportedDepthDataFormats`, `activeDepthDataFormat` assigned after `activeFormat` inside one
   `lockForConfiguration` within `beginConfiguration/commitConfiguration`, and `videoSupportedFrameRateRanges` on a depth format. The order of
   these assignments may need changing if the session resets the depth format.
5. `AVCaptureDevice.default(.builtInTrueDepthCamera, for: .video, position: .front)`, `AVCaptureConnection.automaticallyAdjustsVideoMirroring`,
   `isVideoMirroringSupported`, `isVideoMirrored`, `connection(with: .depthData)`.
6. `AVDepthData`: `converting(toDepthDataType:)`, `depthDataType`, `depthDataAccuracy`/`.Accuracy` cases, `depthDataQuality`/`.Quality` cases, `isDepthDataFiltered`, `depthDataMap`.
7. `AVCameraCalibrationData`: `intrinsicMatrix` (column-major `simd_float3x3`), `intrinsicMatrixReferenceDimensions` (CGSize), `pixelSize`,
   `lensDistortionLookupTable` / `inverseLensDistortionLookupTable` (treated as optional `Data` of Float32), `lensDistortionCenter`,
   `extrinsicMatrix` (treated as `simd_float4x3`, indexed `e[col][row]`). Units of the extrinsics were not verified.
8. `CMMotionManager.startDeviceMotionUpdates(using:to:withHandler:)`, `CMDeviceMotion` fields; the claim that `CMDeviceMotion.timestamp` shares the
   host-time base with sample-buffer timestamps (runtime probe in `meta.clock`).
9. `AVCaptureVideoPreviewLayer.connection.videoOrientation` (deprecated in iOS 17; a warning is expected), used for the preview only.
10. Swift: `guard let (a, b) = optionalTuple`, 4-element tuple comparison for format scoring, large heterogeneous dictionary literals in
    `initialMeta` (may be slow to type-check; add explicit types if the compiler complains), Swift-5-mode concurrency warnings from
    closures capturing `self` across queues.
11. SwiftUI: `.onChange(of:) { }` zero-parameter form (iOS 17, matches existing code), `@AppStorage` with `Double`.
12. The hand-edited `project.pbxproj` entries for `FrontScanRecorder.swift` / `FrontScanWriter.swift` (made-up object IDs); `xcodegen generate` replaces them.

Recorder state machine: `idle -> countdown -> recording -> finalising -> idle`, single `phase` published on the main thread; recording/
countdown/busy are derived from it. Stop during countdown cancels (nothing created). The writer is created on main when the countdown ends,
and the hand-off and the stop both go through the serial data queue, so a stop cannot overtake the start. Not exercised on device.

Also unverified: the loader-compatibility claims above come from reading loader.py, not from running it on a front scan.
