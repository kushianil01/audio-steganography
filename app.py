import streamlit as st
import os
import wave
import struct
from cryptography.fernet import Fernet
import base64
import tempfile
from pathlib import Path
import io

# Page configuration
st.set_page_config(
    page_title="🎵 Audio Steganography Tool",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Add pink gradient background with hearts
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #ffe6f2 0%, #ffb6c1 50%, #ffc0cb 100%);
        min-height: 100vh;
        color: #111 !important;
        position: relative;
    }
    
    /* Hearts background */
    body:before, .stApp:before {
        content: "";
        position: fixed;
        top: 0; left: 0; right: 0; bottom: 0;
        z-index: 0;
        pointer-events: none;
        background-image: url('data:image/svg+xml;utf8,<svg width="40" height="40" viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg"><text x="0" y="32" font-size="32" fill="%23ff69b4">❤</text></svg>');
        opacity: 0.15;
        background-repeat: repeat;
        background-size: 40px 40px;
    }
    
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(90deg, #ff69b4 0%, #ff1493 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 2rem;
    }
    
    .feature-card {
        background: linear-gradient(135deg, #ff69b4 0%, #ff1493 100%);
        padding: 1.5rem;
        border-radius: 15px;
        color: white !important;
        margin: 1rem 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .success-box {
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white !important;
        margin: 1rem 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .info-box {
        background: linear-gradient(135deg, #2196F3 0%, #1976D2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white !important;
        margin: 1rem 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .warning-box {
        background: linear-gradient(135deg, #FF9800 0%, #F57C00 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white !important;
        margin: 1rem 0;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .stButton > button {
        background: linear-gradient(90deg, #ff69b4 0%, #ff1493 100%);
        color: white !important;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 2rem;
        font-weight: bold;
        transition: all 0.3s ease;
        text-shadow: 1px 1px 2px rgba(0,0,0,0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 15px rgba(255,105,180,0.4);
    }
    
    .file-uploader {
        border: 2px dashed #ff69b4;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        color: #111 !important;
    }
    
    /* Make regular text dark for better visibility */
    html, body, [class^="st-"] {
        color: #333 !important;
    }
    
    /* Make sidebar text more visible */
    .css-1d391kg {
        color: #333 !important;
    }
    
    /* Make input text more visible */
    .stTextInput input, .stTextArea textarea {
        color: #333 !important;
        background: rgba(255,255,255,0.9) !important;
    }
</style>
""", unsafe_allow_html=True)

def generate_key():
    """Generate a new encryption key"""
    return Fernet.generate_key()

def save_key(key, filename="secret_key.key"):
    """Save the encryption key to a file"""
    with open(filename, "wb") as key_file:
        key_file.write(key)
    return filename

def load_key(filename="secret_key.key"):
    """Load the encryption key from a file"""
    try:
        with open(filename, "rb") as key_file:
            return key_file.read()
    except FileNotFoundError:
        key = generate_key()
        save_key(key, filename)
        return key

def encrypt_message(message, key):
    """Encrypt a message using the provided key"""
    f = Fernet(key)
    encrypted_message = f.encrypt(message.encode())
    return encrypted_message

def decrypt_message(encrypted_message, key):
    """Decrypt a message using the provided key"""
    f = Fernet(key)
    decrypted_message = f.decrypt(encrypted_message)
    return decrypted_message.decode()

def embed_message(audio_bytes, message, key):
    """Embed an encrypted message into audio bytes"""
    encrypted_message = encrypt_message(message, key)
    
    # Convert audio bytes to wave object
    with io.BytesIO(audio_bytes) as audio_io:
        with wave.open(audio_io, 'rb') as audio:
            frames = audio.readframes(audio.getnframes())
            params = audio.getparams()
    
    # Convert frames to list of integers
    frame_list = list(struct.unpack(f'{len(frames)}B', frames))
    
    # Convert encrypted message to binary
    message_binary = ''.join(format(byte, '08b') for byte in encrypted_message)
    message_length = len(message_binary)
    
    # Check if audio file is large enough
    if len(frame_list) < message_length + 32:
        return None, "Audio file too small to embed message!"
    
    # Embed message length (32 bits) at the beginning
    length_binary = format(message_length, '032b')
    for i in range(32):
        frame_list[i] = (frame_list[i] & 0xFE) | int(length_binary[i])
    
    # Embed the message
    for i in range(message_length):
        frame_list[i + 32] = (frame_list[i + 32] & 0xFE) | int(message_binary[i])
    
    # Convert back to bytes
    new_frames = struct.pack(f'{len(frame_list)}B', *frame_list)
    
    # Create new audio bytes
    output_io = io.BytesIO()
    with wave.open(output_io, 'wb') as output:
        output.setparams(params)
        output.writeframes(new_frames)
    
    return output_io.getvalue(), None

def extract_message(audio_bytes, key):
    """Extract and decrypt a message from audio bytes"""
    with io.BytesIO(audio_bytes) as audio_io:
        with wave.open(audio_io, 'rb') as audio:
            frames = audio.readframes(audio.getnframes())
    
    # Convert frames to list of integers
    frame_list = list(struct.unpack(f'{len(frames)}B', frames))
    
    # Extract message length (first 32 bits)
    length_binary = ''
    for i in range(32):
        length_binary += str(frame_list[i] & 1)
    
    message_length = int(length_binary, 2)
    
    # Extract the message
    message_binary = ''
    for i in range(message_length):
        message_binary += str(frame_list[i + 32] & 1)
    
    # Convert binary back to bytes
    message_bytes = bytearray()
    for i in range(0, len(message_binary), 8):
        byte = message_binary[i:i+8]
        if len(byte) == 8:
            message_bytes.append(int(byte, 2))
    
    # Decrypt the message
    try:
        decrypted_message = decrypt_message(bytes(message_bytes), key)
        return decrypted_message, None
    except Exception as e:
        return None, f"Error decrypting message: {e}"

def main():
    # Header
    st.markdown('<h1 class="main-header">🎵 Audio Steganography Tool</h1>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; font-size: 1.2rem; color: #666;">Hide secret messages in your favorite songs! 🎶</p>', unsafe_allow_html=True)
    
    # Sidebar
    st.sidebar.markdown("## 🎯 Features")
    st.sidebar.markdown("""
    ✨ **Encrypt & Hide Messages**
    - Secure encryption using Fernet
    - Invisible message embedding
    - No audio quality loss
    
    🔓 **Extract Hidden Messages**
    - Easy message extraction
    - Automatic decryption
    - User-friendly interface
    """)
    
    st.sidebar.markdown("## 📋 Instructions")
    st.sidebar.markdown("""
    1. **Upload** a WAV audio file
    2. **Enter** your secret message
    3. **Download** the modified audio
    4. **Share** with your friend
    5. **Extract** the hidden message
    """)
    
    # Main content
    tab1, tab2 = st.tabs(["🔐 Embed Message", "🔓 Extract Message"])
    
    with tab1:
        st.markdown('<div class="feature-card">', unsafe_allow_html=True)
        st.markdown("### 🔐 Embed Secret Message in Audio")
        st.markdown("Upload a WAV file and hide your encrypted message inside it!")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # File upload
        uploaded_file = st.file_uploader(
            "Choose a WAV audio file",
            type=['wav'],
            help="Select a WAV format audio file to embed your message"
        )
        
        if uploaded_file is not None:
            # Display file info
            file_details = {
                "Filename": uploaded_file.name,
                "File size": f"{uploaded_file.size / 1024:.2f} KB",
                "File type": uploaded_file.type
            }
            st.json(file_details)
            
            # Message input
            secret_message = st.text_area(
                "Enter your secret message:",
                placeholder="Type your secret message here...",
                height=100
            )
            
            # Password/key input
            password = st.text_input(
                "Enter a password for encryption:",
                type="password",
                placeholder="Create a strong password"
            )
            
            if st.button("🔐 Encrypt & Embed Message", type="primary"):
                if secret_message and password:
                    with st.spinner("🔐 Encrypting and embedding your message..."):
                        try:
                            # Generate key from password
                            key = base64.urlsafe_b64encode(password.encode().ljust(32)[:32])
                            
                            # Embed message
                            audio_bytes = uploaded_file.read()
                            result_audio, error = embed_message(audio_bytes, secret_message, key)
                            
                            if result_audio:
                                # Create download button
                                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                                st.markdown("### ✅ Success! Message embedded successfully!")
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                                # Download buttons
                                col1, col2 = st.columns(2)
                                with col1:
                                    st.download_button(
                                        label="📥 Download Modified Audio",
                                        data=result_audio,
                                        file_name=f"secret_{uploaded_file.name}",
                                        mime="audio/wav"
                                    )
                                
                                with col2:
                                    st.info("🔑 **Password Required**: Share the password with your friend to decrypt the message!")
                                
                                # Success message
                                st.success(f"🎉 Your secret message has been successfully hidden in the audio file!")
                                st.info("💡 **Next Steps**: Send the modified audio file and password to your friend!")
                                
                            else:
                                st.error(f"❌ Error: {error}")
                                
                        except Exception as e:
                            st.error(f"❌ An error occurred: {str(e)}")
                else:
                    st.warning("⚠️ Please enter both a message and password!")
    
    with tab2:
        st.markdown('<div class="feature-card">', unsafe_allow_html=True)
        st.markdown("### 🔓 Extract Hidden Message from Audio")
        st.markdown("Upload an audio file with a hidden message and extract it!")
        st.markdown('</div>', unsafe_allow_html=True)
        
        # File upload for extraction
        uploaded_file_extract = st.file_uploader(
            "Choose an audio file with hidden message",
            type=['wav'],
            key="extract_uploader",
            help="Select the audio file that contains a hidden message"
        )
        
        if uploaded_file_extract is not None:
            # Display file info
            file_details = {
                "Filename": uploaded_file_extract.name,
                "File size": f"{uploaded_file_extract.size / 1024:.2f} KB",
                "File type": uploaded_file_extract.type
            }
            st.json(file_details)
            
            # Password input for decryption
            extract_password = st.text_input(
                "Enter the password to decrypt:",
                type="password",
                placeholder="Enter the password used for encryption",
                key="extract_password"
            )
            
            if st.button("🔓 Extract Hidden Message", type="primary"):
                if extract_password:
                    with st.spinner("🔓 Extracting and decrypting your message..."):
                        try:
                            # Generate key from password
                            key = base64.urlsafe_b64encode(extract_password.encode().ljust(32)[:32])
                            
                            # Extract message
                            audio_bytes = uploaded_file_extract.read()
                            extracted_message, error = extract_message(audio_bytes, key)
                            
                            if extracted_message:
                                st.markdown('<div class="success-box">', unsafe_allow_html=True)
                                st.markdown("### ✅ Secret Message Found!")
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                                # Display the message in a nice pink box
                                st.markdown(f"""
                                <div style="background: linear-gradient(135deg, #ffb6c1 0%, #ffc0cb 100%); padding: 1.5rem; border-radius: 15px; border-left: 4px solid #ff69b4; box-shadow: 0 4px 16px rgba(255,105,180,0.3);">
                                    <h4 style="color: #ff1493; margin-bottom: 1rem;">📝 Hidden Message:</h4>
                                    <p style="font-size: 1.2rem; font-weight: bold; color: #333; background: rgba(255,255,255,0.8); padding: 1rem; border-radius: 10px;">{extracted_message}</p>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                # Add a manual decryption step
                                st.markdown('<div class="info-box">', unsafe_allow_html=True)
                                st.markdown("### 🔐 Manual Decryption Complete!")
                                st.markdown("The message has been extracted and decrypted successfully!")
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                            else:
                                st.error(f"❌ Error: {error}")
                                
                        except Exception as e:
                            st.error(f"❌ An error occurred: {str(e)}")
                else:
                    st.warning("⚠️ Please enter the password!")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style="text-align: center; color: #666; padding: 1rem;">
        <p>🔒 Secure • 🎵 Audio Steganography • 🚀 Easy to Use</p>
        <p>Built with ❤️ using Streamlit</p>
    </div>
    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main() 