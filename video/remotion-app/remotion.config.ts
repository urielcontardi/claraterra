import { Config } from "@remotion/cli/config";

Config.setVideoImageFormat("jpeg");
Config.setOverwriteOutput(true);
Config.setBrowserExecutable("/usr/bin/google-chrome");
Config.setChromeMode("chrome-for-testing");

// GPU hardware acceleration for AMD Radeon RX 580 (Mesa radeonsi/EGL on Linux).
// Validated via `npx remotion gpu`: enables hardware-accelerated Canvas,
// Compositing, Rasterization, OpenGL, Video Decode, WebGL, and WebGPU.
Config.setChromiumOpenGlRenderer("angle-egl");

// Keep FFmpeg video encoding on software (libx264): Remotion's Linux FFmpeg
// hardware acceleration path only targets NVIDIA NVENC (h264_nvenc), not AMD VA-API.
Config.setHardwareAcceleration("disable");
