import streamlit as st
import yt_dlp
import os
import subprocess
import glob
import zipfile
import base64
import time
import json
import uuid
import platform

# --- 2 GB MAX UPLOAD STREAMLIT CONFIGURATION BYPASS ---
st.config.set_option("server.maxUploadSize", 2048)

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="CapCut Clipper Pro Studio",
    page_icon="🎬",
    layout="wide"
)

# --- MULTI-USER DIRECTORY ENGINE ---
if 'user_folder' not in st.session_state:
    unique_id = str(uuid.uuid4())[:8]
    st.session_state.user_folder = os.path.join(os.getcwd(), f"workspace_{unique_id}")

os.makedirs(st.session_state.user_folder, exist_ok=True)

# Create an asset directory for fonts if it doesn't exist
os.makedirs(os.path.join(os.getcwd(), "fonts"), exist_ok=True)

def get_user_path(filename):
    return os.path.join(st.session_state.user_folder, filename)

# --- DYNAMIC FFMEPG BINARY RESOLVER FOR WINDOWS & LINUX/ANDROID ---
def get_ffmpeg_path():
    if platform.system() == "Linux":
        return "ffmpeg"  # Cloud Server / Android Web Service standard path
    else:
        return os.path.join(os.getcwd(), 'ffmpeg.exe') # Fallback to local Windows bin

# --- PERMANENT JSON PRESETS DATABASE ENGINE ---
PRESETS_FILE = "presets.json"

def load_permanent_presets():
    if os.path.exists(PRESETS_FILE):
        try:
            with open(PRESETS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            pass
    return {
        "Default Shorts Settings": {
            "aspect_ratio": "Vertical (9:16) - True Shorts Center Crop",
            "video_zoom": 100, "video_y_offset": 0,
            "slicing_mode": "🤖 Auto AI Segments Multi-Clipper", "duration_sec": 30, "num_clips_input": 5,
            "show_top": True, "top_text": "🔥 VIRAL INSTANT MOMENT", "top_font": "Impact", "top_color": "#C8A80D", "top_size": 40, "top_x": 0, "top_y": -250,
            "show_bot": True, "bot_text": "SUBSCRIBE FOR MORE! 🚀", "bot_font": "Arial Black", "bot_color": "#FFFFFF", "bot_size": 35, "bot_x": 0, "bot_y": 250,
            "selected_filters": []
        }
    }

def save_permanent_presets(presets_dict):
    try:
        with open(PRESETS_FILE, "w") as f:
            json.dump(presets_dict, f, indent=4)
    except Exception as e:
        st.error(f"Preset Save Error: {str(e)}")

if 'presets' not in st.session_state:
    st.session_state.presets = load_permanent_presets()

# --- INITIALIZE APP CONTROL STATES ---
if 'video_path' not in st.session_state:
    st.session_state.video_path = None
if 'preview_frame_path' not in st.session_state:
    st.session_state.preview_frame_path = None
if 'yt_title' not in st.session_state:
    st.session_state.yt_title = None
if 'yt_thumbnail' not in st.session_state:
    st.session_state.yt_thumbnail = None
if 'downloaded_res' not in st.session_state:
    st.session_state.downloaded_res = None

# --- BALANCED HIGH-VISIBILITY TYPOGRAPHY OVERRIDE ---
st.markdown(
    """
    <style>
    .main-title { font-size: 38px !important; font-weight: 800 !important; text-align: center; margin-bottom: 25px; }
    .stSubheader p, h3 { font-size: 22px !important; font-weight: 800 !important; margin-top: 15px !important; margin-bottom: 10px !important; }
    label, p, div[data-testid="stWidgetLabel"] p, .stMarkdown p { font-size: 18px !important; font-weight: 700 !important; }
    input, div[data-testid="stSelectbox"] div, div[data-testid="stNumberInput"] input { font-size: 16px !important; font-weight: 700 !important; height: 42px !important; }
    div[data-testid="stSlider"] div { font-size: 15px !important; font-weight: 700 !important; }
    .stButton>button { font-weight: 800 !important; font-size: 18px !important; width: 100%; height: 50px !important; }
    .export-container { text-align: center; display: flex; justify-content: center; margin: 25px 0; }
    </style>
    """,
    unsafe_allow_html=True
)

def format_time_duration(seconds):
    if seconds <= 0: return "00s"
    h, m, s = int(seconds // 3600), int((seconds % 3600) // 60), int(seconds % 60)
    parts = []
    if h > 0: parts.append(f"{h:02d}h")
    if m > 0 or h > 0: parts.append(f"{m:02d}m")
    parts.append(f"{s:02d}s")
    return " ".join(parts)

def get_base64_image(img_path):
    if os.path.exists(img_path):
        with open(img_path, "rb") as image_file:
            return f"data:image/jpeg;base64,{base64.b64encode(image_file.read()).decode()}"
    return ""

def len_probe_resolution(file_path):
    try:
        ffmpeg_path = get_ffmpeg_path()
        cmd = [ffmpeg_path, '-i', file_path]
        result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for line in result.stderr.split('\n'):
            if "Video:" in line and "x" in line:
                parts = line.split(',')
                for p in parts:
                    if "x" in p and any(res in p for res in ["240", "360", "480", "720", "1080", "1440", "2160"]):
                        return p.strip().split(' ')[0]
    except Exception: pass
    return "Unknown Resolution"

def hard_clean_workspace():
    for f in glob.glob(os.path.join(st.session_state.user_folder, "clip_*.mp4")) + \
             glob.glob(os.path.join(st.session_state.user_folder, "*.f400.mp4")) + \
             [get_user_path("downloaded_video.mp4"), get_user_path("preview_frame.jpg"), get_user_path("all_clips.zip")]:
        if os.path.exists(f):
            try: os.remove(f)
            except Exception: pass

# HEADER ACTION DECK
col_head, col_rst = st.columns([0.75, 0.25])
with col_head:
    st.markdown('<div class="main-title">🎬 CapCut Clipper Pro Studio</div>', unsafe_allow_html=True)
with col_rst:
    if st.button("🗑 Wipe App Space & Reset", key="global_reset_trigger"):
        hard_clean_workspace()
        st.session_state.video_path = None
        st.session_state.preview_frame_path = None
        st.session_state.yt_title = None
        st.session_state.yt_thumbnail = None
        st.session_state.downloaded_res = None
        st.success("Workspace reset successfully!")
        time.sleep(1)
        st.rerun()

st.markdown("---")

st.subheader("💾 2. Custom Permanent Presets Manager")
col_p1, col_p2 = st.columns(2)

with col_p1:
    preset_options = list(st.session_state.presets.keys())
    selected_preset = st.selectbox("Select Active Permanent Profile:", preset_options, key="active_preset_selector")
    active_data = st.session_state.presets[selected_preset]

col_main, col_preview = st.columns([1.1, 0.9])

with col_main:
    st.subheader("📁 1. Video Source Input (Up to 2 GB Support)")
    src_mode = st.radio("Choose Input Method:", ["YouTube URL Link", "Direct Local Video Upload"], horizontal=True)
    
    if src_mode == "YouTube URL Link":
        col_url, col_res = st.columns([0.65, 0.35])
        with col_url:
            video_url = st.text_input("Enter YouTube URL:", value="", placeholder="Paste your target link here...", key="yt_url_input")
        with col_res:
            download_res_choice = st.selectbox("Select Target Download Quality:", ["1080p Premium 60fps (Full HD)", "4K UHD Master (2160p)", "720p Balanced (Standard HD)"], index=0)
            
        progress_bar_dl = st.progress(0)
        dl_status = st.empty()
        
        if st.button("📥 Fetch & Download YouTube Stream"):
            if video_url:
                try:
                    with st.spinner("Clearing old files..."): hard_clean_workspace()
                    dl_status.info("⏳ Analyzing YouTube media manifest layers...")
                    
                    if "4K" in download_res_choice:
                        res_height = "2160"
                    elif "720p" in download_res_choice:
                        res_height = "720"
                    else:
                        res_height = "1080"
                        
                    # Pure Native High-Speed Downloader Loop Logic
                    def native_progress_hook(d):
                        if d['status'] == 'downloading':
                            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
                            downloaded = d.get('downloaded_bytes', 0)
                            if total > 0:
                                pct = downloaded / total
                                progress_bar_dl.progress(pct)
                                downloaded_mb = downloaded / (1024 * 1024)
                                total_mb = total / (1024 * 1024)
                                eta_str = format_time_duration(d.get('eta', 0))
                                dl_status.markdown(
                                    f"""
                                    📥 **Downloading Native High-Resolution Stream...**\n
                                    📦 **Data Size:** `{downloaded_mb:.2f} MB` / `{total_mb:.2f} MB` ({int(pct*100)}%)\n
                                    ⏳ **Remaining Estimated Time (ETA):** `{eta_str}`
                                    """
                                )
                                
                    format_rule = f'bestvideo[fps>=60][height<={res_height}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={res_height}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={res_height}]+bestaudio/best[height<={res_height}]/best'
                    
                    target_file_path = get_user_path("downloaded_video.mp4")
                    ffmpeg_binary_path = get_ffmpeg_path()
                    
                    ydl_opts = {
                        'format': format_rule,
                        'outtmpl': target_file_path,
                        'quiet': True,
                        'merge_output_format': 'mp4',
                        'progress_hooks': [native_progress_hook],
                        'nocheckcertificate': True,
                        'ignoreerrors': True,
                        'geo_bypass': True,
                        'extractor_args': {'youtube': {'player_client': ['web', 'android']}},
                        'ffmpeg_location': ffmpeg_binary_path if (platform.system() != "Linux" and os.path.exists(ffmpeg_binary_path)) else "ffmpeg"
                    }
                    if os.path.exists("cookies.txt"): ydl_opts['cookiefile'] = 'cookies.txt'
                    
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(video_url, download=False)
                        st.session_state.yt_title = info.get('title', 'Unknown Title')
                        st.session_state.yt_thumbnail = info.get('thumbnail', '')
                        ydl.download([video_url])
                        
                    if os.path.exists(target_file_path) and os.path.getsize(target_file_path) > 0:
                        st.session_state.video_path = target_file_path
                        st.session_state.downloaded_res = len_probe_resolution(target_file_path)
                        subprocess.run([ffmpeg_binary_path, '-y', '-i', target_file_path, '-vframes', '1', '-f', 'image2', get_user_path("preview_frame.jpg")], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                        dl_status.empty()
                        progress_bar_dl.empty()
                        st.rerun()
                    else: st.error("❌ Download Engine Fault. Use 'Direct Local Video Upload' tab.")
                except Exception as e: st.error(f"Download Error: {str(e)}")
    else:
        uploaded_file = st.file_uploader("Upload local video file (Max 2 GB):", type=["mp4", "mov"])
        if uploaded_file is not None:
            target_file_path = get_user_path("downloaded_video.mp4")
            upload_status = st.empty()
            with upload_status.container():
                st.warning("⏳ Processing large video packet data stream to system workspace...")
            with open(target_file_path, "wb") as f: f.write(uploaded_file.getbuffer())
            st.session_state.video_path = target_file_path
            st.session_state.yt_title = uploaded_file.name
            st.session_state.yt_thumbnail = None
            st.session_state.downloaded_res = len_probe_resolution(target_file_path)
            ffmpeg_path = get_ffmpeg_path()
            subprocess.run([ffmpeg_path, '-y', '-i', target_file_path, '-vframes', '1', '-f', 'image2', get_user_path("preview_frame.jpg")], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            upload_status.empty()
            st.rerun()

    if st.session_state.video_path and os.path.exists(st.session_state.video_path) and st.session_state.downloaded_res:
        st.success(f"🎉 Success! Video active at **[{st.session_state.downloaded_res}]** resolution!")

    st.markdown("---")
    st.subheader("📐 3. Aspect Ratio Format Tiles")
    ratio_list = ["Vertical (9:16) - True Shorts Center Crop", "Vertical (9:16) - Letterbox Top/Bottom Black Screen Padding", "Original Resolution Standard", "Horizontal (16:9) Wide Screen"]
    
    preset_ratio = active_data.get("aspect_ratio", ratio_list[0])
    ratio_idx = ratio_list.index(preset_ratio) if preset_ratio in ratio_list else 0
    
    aspect_ratio = st.radio("Select Layout Format Type:", ratio_list, index=ratio_idx)
    
    video_zoom = 1.0
    video_y_offset = 0
    if "9:16" in aspect_ratio:
        col_pad1, col_pad2 = st.columns(2)
        with col_pad1:
            if "Letterbox" in aspect_ratio: 
                video_zoom = st.slider("Manual Scale Video (Max 10x)", 1.0, 10.0, float(active_data.get("video_zoom", 100)/100.0), step=0.1)
            else: 
                video_zoom = st.slider("Manual Scale/Zoom Video (%)", 50, 300, int(active_data.get("video_zoom", 100))) / 100.0
        with col_pad2: 
            video_y_offset = st.slider("Position Shift Offset (Y-Axis)", -150, 150, int(active_data.get("video_y_offset", 0)))

    st.markdown("---")
    st.subheader("✂ 4. Slicing Config & Ranges")
    slice_list = ["🤖 Auto AI Segments Multi-Clipper", "⏱ Manual Custom Range (Seconds)"]
    slice_idx = slice_list.index(active_data.get("slicing_mode", slice_list[0])) if active_data.get("slicing_mode") in slice_list else 0
    slicing_mode = st.radio("Slicing Mode Profile:", slice_list, index=slice_idx, horizontal=True)
    
    start_sec, duration_sec, num_clips_input = 0, 30, 5
    if slicing_mode == "⏱ Manual Custom Range (Seconds)":
        slice_range = st.slider("Select Cut Range Window:", 0, 3600, (10, 40))
        start_sec, duration_sec, num_clips_input = slice_range[0], slice_range[1] - slice_range[0], 1
    else:
        col_s1, col_s2 = st.columns(2)
        with col_s1: duration_sec = st.number_input("Clip Duration (seconds):", min_value=1, value=int(active_data.get("duration_sec", 30)))
        with col_s2: num_clips_input = st.slider("Quantity of clips to extract:", 1, 200, int(active_data.get("num_clips_input", 5)))

    st.markdown("---")
    st.subheader("✍ 5. Typography Positioning Engine")
    font_map = {"Impact": "impact.ttf", "Arial Black": "ariblk.ttf", "Comic Sans": "comic.ttf", "Courier New": "courbd.ttf", "Georgia Bold": "georgiab.ttf"}
    font_keys = list(font_map.keys())
    
    st.write("📌 **Top Text Track:**")
    show_top = st.checkbox("Show Top Text Track (On/Off)", value=active_data.get("show_top", True))
    top_text, top_font, top_color, top_size, top_x, top_y = "", "Impact", "#C8A80D", 40, 0, -250
    if show_top:
        col_t1, col_t2, col_t3 = st.columns([1, 1, 1])
        with col_t1: top_text = st.text_input("Top Text Overlay:", value=active_data.get("top_text", "🔥 VIRAL INSTANT MOMENT"))
        with col_t2: top_font = st.selectbox("Top Font Profile:", font_keys, index=font_keys.index(active_data.get("top_font", "Impact")) if active_data.get("top_font") in font_keys else 0)
        with col_t3: top_color = st.color_picker("Top Color Hex:", active_data.get("top_color", "#C8A80D"))
        col_t_pos1, col_t_pos2, col_t_pos3 = st.columns(3)
        with col_t_pos1: top_size = st.slider("Top Font Size (px)", 10, 150, int(active_data.get("top_size", 40)))
        with col_t_pos2: top_x = st.slider("Top Horiz Shift (X-Axis)", -500, 500, int(active_data.get("top_x", 0)))
        with col_t_pos3: top_y = st.slider("Top Vert Shift (Y-Axis)", -1000, 1000, int(active_data.get("top_y", -250)))

    st.write("📌 **Bottom Text Track:**")
    show_bot = st.checkbox("Show Bottom Text Track (On/Off)", value=active_data.get("show_bot", True))
    bot_text, bot_font, bot_color, bot_size, bot_x, bot_y = "", "Arial Black", "#FFFFFF", 35, 0, 250
    if show_bot:
        col_b1, col_b2, col_b3 = st.columns([1, 1, 1])
        with col_b1: bot_text = st.text_input("Bottom Text Overlay:", value=active_data.get("bot_text", "SUBSCRIBE FOR MORE! 🚀"))
        with col_b2: bot_font = st.selectbox("Bottom Font Profile:", font_keys, index=font_keys.index(active_data.get("bot_font", "Arial Black")) if active_data.get("bot_font") in font_keys else 1)
        with col_b3: bot_color = st.color_picker("Bottom Color Hex:", active_data.get("bot_color", "#FFFFFF"))
        col_b_pos1, col_b_pos2, col_b_pos3 = st.columns(3)
        with col_b_pos1: bot_size = st.slider("Bottom Font Size (px)", 10, 150, int(active_data.get("bot_size", 35)))
        with col_b_pos2: bot_x = st.slider("Bottom Horiz Shift (X-Axis)", -500, 500, int(active_data.get("bot_x", 0)))
        with col_b_pos3: bot_y = st.slider("Bottom Vert Shift (Y-Axis)", -1000, 1000, int(active_data.get("bot_y", 250)))

    st.markdown("---")
    st.subheader("🎨 6. CapCut Professional Filter Expansion Suite")
    filters_options = ["4K Ultra Enhance", "8K Cinematic Suite", "Oppenheimer B&W (Classic)", "Gotham Noir (Deep Dark B&W)", "CC Vibrant Multi-Saturate", "Cyberpunk Neon Green/Pink", "Vintage Retro 90s Grain", "Warm Sunset Golden Hour", "Deep Teal & Orange Hollywood", "Horror Shadow Green", "Flash Matrix Soft Blur"]
    selected_filters = st.multiselect("Choose Stacked Rendering Filters:", filters_options, default=active_data.get("selected_filters", []))

with col_p2:
    preset_name_input = st.text_input("Save Matrix Setup State Config As:", placeholder="Enter profile name here...", key="new_preset_name_input")
    if st.button("💾 Bind Setup and Lock Save Profile Permanently"):
        if preset_name_input:
            st.session_state.presets[preset_name_input] = {
                "aspect_ratio": aspect_ratio,
                "video_zoom": int(video_zoom * 100) if "Letterbox" not in aspect_ratio else int(video_zoom * 100),
                "video_y_offset": video_y_offset, "slicing_mode": slicing_mode, "duration_sec": duration_sec, "num_clips_input": num_clips_input,
                "show_top": show_top, "top_text": top_text, "top_font": top_font, "top_color": top_color, "top_size": top_size, "top_x": top_x, "top_y": top_y,
                "show_bot": show_bot, "bot_text": bot_text, "bot_font": bot_font, "bot_color": bot_color, "bot_size": bot_size, "bot_x": bot_x, "bot_y": bot_y,
                "selected_filters": selected_filters
            }
            save_permanent_presets(st.session_state.presets)
            st.success(f"🎉 Success! Config Preset '{preset_name_input}' compiled permanently!")
            time.sleep(1)
            st.rerun()

with col_preview:
    st.subheader("📺 Real-Time Media Canvas Preview")
    
    if st.session_state.yt_title:
        st.markdown(f"### 🎥 **{st.session_state.yt_title}**")
    if st.session_state.yt_thumbnail:
        st.image(st.session_state.yt_thumbnail, width=300)
    
    if st.session_state.video_path and os.path.exists(st.session_state.video_path):
        preview_frame_file = get_user_path("preview_frame.jpg")
        b64_frame = get_base64_image(preview_frame_file)
        canvas_width, canvas_height = ("220px", "390px") if "9:16" in aspect_ratio else ("100%", "240px")
        preview_scale_factor = 3.9 if "9:16" in aspect_ratio else 1.0
        
        css_filter_effects = ""
        if any(x in selected_filters for x in ["Oppenheimer B&W (Classic)", "Gotham Noir (Deep Dark B&W)"]): css_filter_effects += " contrast(140%) grayscale(100%);"
        if "4K Ultra Enhance" in selected_filters or "8K Cinematic Suite" in selected_filters: css_filter_effects += " saturate(120%) contrast(105%);"
        if "CC Vibrant Multi-Saturate" in selected_filters: css_filter_effects += " saturate(160%) contrast(110%);"
        if "Cyberpunk Neon Green/Pink" in selected_filters: css_filter_effects += " hue-rotate(90deg) saturate(140%);"
        if "Warm Sunset Golden Hour" in selected_filters: css_filter_effects += " sepia(40%) saturate(130%) contrast(105%);"

        if "True Shorts Center Crop" in aspect_ratio:
            inner_content_css = f"background-image: url('{b64_frame}'); background-size: cover; background-position: center; width: 100%; height: 100%; position: absolute; transform: scale({video_zoom}); filter: {css_filter_effects if css_filter_effects else 'none'};"
        elif "Letterbox Top/Bottom" in aspect_ratio:
            inner_content_css = f"background-image: url('{b64_frame}'); background-size: contain; background-repeat: no-repeat; background-position: center; width: 100%; height: 100%; position: absolute; transform: scale({video_zoom}) translateY({video_y_offset / preview_scale_factor}px); filter: {css_filter_effects if css_filter_effects else 'none'};"
        else:
            inner_content_css = f"background-image: url('{b64_frame}'); background-size: contain; background-repeat: no-repeat; background-position: center; width: 100%; height: 100%; position: absolute; filter: {css_filter_effects if css_filter_effects else 'none'};"

        top_html_str = f'<div style="position: absolute; transform: translate({top_x / (preview_scale_factor/2)}px, {top_y / preview_scale_factor}px); color: {top_color}; font-size: {top_size / (preview_scale_factor/1.5)}px; font-family: sans-serif; font-weight: bold; text-shadow: 2px 2px 4px #000; text-align: center; width: 90%; z-index: 20; pointer-events: none; line-height: 1.2;">{top_text}</div>' if show_top else ''
        bot_html_str = f'<div style="position: absolute; transform: translate({bot_x / (preview_scale_factor/2)}px, {bot_y / preview_scale_factor}px); color: {bot_color}; font-size: {bot_size / (preview_scale_factor/1.5)}px; font-family: sans-serif; font-weight: bold; text-shadow: 2px 2px 4px #000; text-align: center; width: 90%; z-index: 20; pointer-events: none; line-height: 1.2;">{bot_text}</div>' if show_bot else ''

        st.markdown(
            f"""
            <div style="background-color: #000000; width: {canvas_width}; height: {canvas_height}; margin: 20px auto; border-radius: 12px; position: relative; border: 3px solid #C8A80D; overflow: hidden; display: flex; align-items: center; justify-content: center;">
                <div style="{inner_content_css}"></div>
                {top_html_str}
                {bot_html_str}
            </div>
            """,
            unsafe_allow_html=True
        )
    else:
        st.warning("⚠️ Live Preview Engine Offline.")
    
    st.markdown("---")
    export_res_choice = st.selectbox("Select Target Export Clip Resolution:", ["1080p Premium (Full HD Standard)", "4K UHD Master (2160p Edition)", "720p Balanced (Standard HD)"], index=0)
    
    st.markdown('<div class="export-container">', unsafe_allow_html=True)
    export_triggered = st.button("🚀 EXPORT CLIPS")
    st.markdown('</div>', unsafe_allow_html=True)
    
    if export_triggered:
        if st.session_state.video_path and os.path.exists(st.session_state.video_path):
            progress_bar, status_text = st.progress(0), st.empty()
            
            try:
                for old_clip in glob.glob(os.path.join(st.session_state.user_folder, "clip_*.mp4")) + [get_user_path("all_clips.zip")]:
                    if os.path.exists(old_clip): os.remove(old_clip)
                
                ffmpeg_path = get_ffmpeg_path()
                vf_filters = []
                
                added_filters = set()
                for f in selected_filters:
                    if ("4K Ultra Enhance" in f or "8K Cinematic Suite" in f) and "enhance" not in added_filters:
                        vf_filters.append("unsharp=5:5:1.0:5:5:0.0,eq=contrast=1.06:saturation=1.20")
                        added_filters.add("enhance")
                    elif ("Oppenheimer B&W" in f or "Gotham Noir" in f) and "bw" not in added_filters:
                        vf_filters.append("hue=s=0,eq=contrast=1.3:brightness=-0.05")
                        added_filters.add("bw")
                    elif "CC Vibrant Multi-Saturate" in f and "vibrant" not in added_filters:
                        vf_filters.append("eq=contrast=1.1:saturation=1.5")
                        added_filters.add("vibrant")
                    elif "Cyberpunk Neon" in f and "cyber" not in added_filters:
                        vf_filters.append("hue=h=90,eq=saturation=1.4")
                        added_filters.add("cyber")
                    elif "Vintage Retro 90s Grain" in f and "retro" not in added_filters:
                        vf_filters.append("noise=alls=12:allf=t+u,eq=contrast=0.95:brightness=-0.02")
                        added_filters.add("retro")
                    elif "Warm Sunset Golden Hour" in f and "sunset" not in added_filters:
                        vf_filters.append("colorbalance=rs=0.15:gs=0.02:bs=-0.1,eq=saturation=1.25")
                        added_filters.add("sunset")
                    elif "Deep Teal & Orange" in f and "teal" not in added_filters:
                        vf_filters.append("colorbalance=rh=0.1:gh=-0.02:bh=-0.1:rm=-0.08:gm=0.02:bm=0.12")
                        added_filters.add("teal")
                    elif "Horror Shadow Green" in f and "horror" not in added_filters:
                        vf_filters.append("colorbalance=gs=0.2:gm=0.1,eq=contrast=1.2:brightness=-0.05")
                        added_filters.add("horror")
                    elif "Flash Matrix Soft Blur" in f and "blur" not in added_filters:
                        vf_filters.append("boxblur=1:1")
                        added_filters.add("blur")
                        
                filter_str = ",".join(vf_filters) if vf_filters else ""
                font_top_file, font_bot_file = font_map[top_font], font_map[bot_font]
                
                # Cross-platform font file path fallback structure
                font_base_dir = "" if platform.system() == "Linux" else "C\\:\\\\Windows\\\\Fonts\\\\"
                
                drawtext_layers = []
                if show_top and top_text:
                    drawtext_layers.append(f"drawtext=fontfile='{font_base_dir}{font_top_file}':text='{top_text}':fontcolor={top_color}:fontsize={top_size}:borderw=4:bordercolor=black:x=(w-text_w)/2+{top_x}:y=(h-text_h)/2+{top_y}")
                if show_bot and bot_text:
                    drawtext_layers.append(f"drawtext=fontfile='{font_base_dir}{font_bot_file}':text='{bot_text}':fontcolor={bot_color}:fontsize={bot_size}:borderw=4:bordercolor=black:x=(w-text_w)/2+{bot_x}:y=(h-text_h)/2+{bot_y}")
                
                drawtext_str = ",".join(drawtext_layers) if drawtext_layers else ""

                if "4K" in export_res_choice:
                    out_w, out_h = (2160, 3840) if "9:16" in aspect_ratio else ((3840, 2160) if "16:9" in aspect_ratio else (3840, 2160))
                elif "720p" in export_res_choice:
                    out_w, out_h = (720, 1280) if "9:16" in aspect_ratio else ((1280, 720) if "16:9" in aspect_ratio else (1280, 720))
                else:
                    out_w, out_h = (1080, 1920) if "9:16" in aspect_ratio else ((1920, 1080) if "16:9" in aspect_ratio else (1280, 720))

                for i in range(num_clips_input):
                    clip_start_time = time.time()
                    output_filename = get_user_path(f"clip_{i+1}.mp4")
                    current_start = start_sec + (i * duration_sec)
                    
                    w_zoom_target = int(out_w * video_zoom)
                    h_zoom_target = int(out_h * video_zoom)
                    
                    if "True Shorts Center Crop" in aspect_ratio:
                        scaled_w = int(out_h * 16 // 9 * video_zoom)
                        scaled_h = int(out_h * video_zoom)
                        base_vf = f"scale={scaled_w}:{scaled_h},crop={out_w}:{out_h}:(iw-{out_w})/2:(ih-{out_h})/2,setsar=1"
                        
                    elif "Letterbox Top/Bottom" in aspect_ratio:
                        calc_h_letterbox = int((out_w * 9 // 16) * video_zoom)
                        base_vf = f"scale={w_zoom_target}:{calc_h_letterbox}:force_original_aspect_ratio=decrease,pad={max(w_zoom_target, out_w)}:{max(calc_h_letterbox, out_h)}:(ow-iw)/2:(oh-ih)/2+{video_y_offset}:black,scale={out_w}:{out_h},setsar=1"
                    else:
                        base_vf = f"scale={out_w}:{out_h}:force_original_aspect_ratio=decrease,pad={out_w}:{out_h}:(ow-iw)/2:(oh-ih)/2,setsar=1"
                    
                    full_filter_chain = base_vf
                    if drawtext_str: full_filter_chain += f",{drawtext_str}"
                    if filter_str: full_filter_chain += f",{filter_str}"
                    
                    video_bitrate = '25M' if "4K" in export_res_choice else '6M'
                    audio_bitrate = '320k' if "4K" in export_res_choice else '128k'
                    
                    cmd = [
                        ffmpeg_path, '-y', '-ss', str(current_start), '-i', st.session_state.video_path,
                        '-t', str(duration_sec), '-vf', full_filter_chain,
                        '-c:v', 'libx264', '-b:v', video_bitrate, '-c:a', 'aac', '-b:a', audio_bitrate, output_filename
                    ]
                    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
                    
                    single_clip_duration = time.time() - clip_start_time
                    expected_time_seconds = int((num_clips_input - (i + 1)) * single_clip_duration)
                    
                    current_percentage = int(((i + 1) / num_clips_input) * 100)
                    progress_bar.progress(current_percentage / 100)
                    status_text.write(f"⚙ Render Tracks: {i+1}/{num_clips_input} Channels Compressed | ETA: {format_time_duration(expected_time_seconds)}")
                
                zip_target_path = get_user_path('all_clips.zip')
                with zipfile.ZipFile(zip_target_path, 'w') as zipF:
                    for clip_file in glob.glob(os.path.join(st.session_state.user_folder, "clip_*.mp4")): 
                        zipF.write(clip_file, os.path.basename(clip_file))
                        
                status_text.empty(); progress_bar.empty()
                st.success(f"🎉 Export Success! Total {num_clips_input} clips created at {export_res_choice} config!")
                st.rerun()
            except Exception as e: st.error(f"Processing Error: {str(e)}")
        else: st.error("❌ Action Blocked: Target source data missing!")

    st.markdown("---")
    st.subheader("📁 Exported Library Panel")
    rendered_clips = sorted(glob.glob(os.path.join(st.session_state.user_folder, "clip_*.mp4")))
    zip_check_path = get_user_path("all_clips.zip")
    
    if rendered_clips and os.path.exists(zip_check_path):
        with open(zip_check_path, "rb") as zf:
            st.download_button(label="📥 DOWNLOAD ALL CLIPS TOGETHER (ZIP)", data=zf, file_name="all_clips.zip", mime="application/zip")
        st.markdown("<br>", unsafe_allow_html=True)
        for clip in rendered_clips:
            clip_name = os.path.basename(clip)
            st.markdown(f"<div style='padding: 15px; border: 1px solid #ccc; margin-bottom: 15px; border-radius: 8px;'>", unsafe_allow_html=True)
            col_c_info, col_c_player = st.columns([0.4, 0.6])
            with col_c_info:
                st.write(f"🎬 **Track Profile: {clip_name}**")
                with open(clip, "rb") as file:
                    st.download_button(label=f"📥 Download {clip_name}", data=file, file_name=clip_name, mime="video/mp4", key=f"dl_{clip_name}")
            with col_c_player: st.video(clip)
            st.markdown("</div>", unsafe_allow_html=True)
    else: st.write("📂 No active clips rendered yet.")