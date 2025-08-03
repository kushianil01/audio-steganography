import os
import wave
import struct
from cryptography.fernet import Fernet
import base64

def generate_key():
    """Generate a new encryption key"""
    return Fernet.generate_key()

def save_key(key, filename="secret_key.key"):
    """Save the encryption key to a file"""
    with open(filename, "wb") as key_file:
        key_file.write(key)
    print(f"Key saved to {filename}")

def load_key(filename="secret_key.key"):
    """Load the encryption key from a file"""
    try:
        with open(filename, "rb") as key_file:
            return key_file.read()
    except FileNotFoundError:
        print("Key file not found. Generating new key...")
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

def embed_message(audio_file, message, key):
    """Embed an encrypted message into an audio file"""
    print("Encrypting message...")
    encrypted_message = encrypt_message(message, key)
    
    print("Reading audio file...")
    with wave.open(audio_file, 'rb') as audio:
        # Get audio parameters
        frames = audio.readframes(audio.getnframes())
        params = audio.getparams()
    
    # Convert frames to list of integers
    frame_list = list(struct.unpack(f'{len(frames)}B', frames))
    
    # Convert encrypted message to binary
    message_binary = ''.join(format(byte, '08b') for byte in encrypted_message)
    message_length = len(message_binary)
    
    print(f"Message length in bits: {message_length}")
    
    # Check if audio file is large enough
    if len(frame_list) < message_length + 32:  # 32 bits for message length
        print("Error: Audio file too small to embed message!")
        return False
    
    # Embed message length (32 bits) at the beginning
    length_binary = format(message_length, '032b')
    for i in range(32):
        frame_list[i] = (frame_list[i] & 0xFE) | int(length_binary[i])
    
    # Embed the message
    for i in range(message_length):
        frame_list[i + 32] = (frame_list[i + 32] & 0xFE) | int(message_binary[i])
    
    # Convert back to bytes
    new_frames = struct.pack(f'{len(frame_list)}B', *frame_list)
    
    # Save the modified audio file
    output_file = audio_file.replace('.wav', '_with_message.wav')
    with wave.open(output_file, 'wb') as output:
        output.setparams(params)
        output.writeframes(new_frames)
    
    print(f"Message embedded successfully! Output file: {output_file}")
    return True

def extract_message(audio_file, key):
    """Extract and decrypt a message from an audio file"""
    print("Reading audio file...")
    with wave.open(audio_file, 'rb') as audio:
        frames = audio.readframes(audio.getnframes())
    
    # Convert frames to list of integers
    frame_list = list(struct.unpack(f'{len(frames)}B', frames))
    
    # Extract message length (first 32 bits)
    length_binary = ''
    for i in range(32):
        length_binary += str(frame_list[i] & 1)
    
    message_length = int(length_binary, 2)
    print(f"Extracted message length: {message_length} bits")
    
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
    print("Decrypting message...")
    try:
        decrypted_message = decrypt_message(bytes(message_bytes), key)
        return decrypted_message
    except Exception as e:
        print(f"Error decrypting message: {e}")
        return None

def list_songs():
    """List all WAV files in the current directory"""
    songs = [f for f in os.listdir() if f.endswith('.wav')]
    if not songs:
        print("No WAV files found in the current directory!")
        print("Please add a WAV file named 'song.wav' to this folder.")
        return []
    
    print("Available Songs:")
    for idx, song in enumerate(songs):
        print(f"{idx+1}. {song}")
    return songs

def embed_message_menu():
    """Menu for embedding a message"""
    songs = list_songs()
    if not songs:
        return
    
    print("\n--- Embed Message ---")
    for idx, song in enumerate(songs):
        print(f"{idx+1}. {song}")
    
    try:
        choice = int(input("Choose a song (enter number): ")) - 1
        if 0 <= choice < len(songs):
            selected_song = songs[choice]
            message = input("Enter your secret message: ")
            
            # Load or generate key
            key = load_key()
            
            # Embed the message
            success = embed_message(selected_song, message, key)
            if success:
                print("\n✅ Message embedded successfully!")
                print(f"📁 Original file: {selected_song}")
                print(f"📁 New file with message: {selected_song.replace('.wav', '_with_message.wav')}")
                print(f"🔑 Key file: secret_key.key")
                print("\n💡 Share both the new audio file and the key file with your friend!")
            else:
                print("❌ Failed to embed message!")
        else:
            print("Invalid choice!")
    except ValueError:
        print("Please enter a valid number!")

def extract_message_menu():
    """Menu for extracting a message"""
    songs = list_songs()
    if not songs:
        return
    
    print("\n--- Extract Message ---")
    for idx, song in enumerate(songs):
        print(f"{idx+1}. {song}")
    
    try:
        choice = int(input("Choose a song with embedded message (enter number): ")) - 1
        if 0 <= choice < len(songs):
            selected_song = songs[choice]
            
            # Load key
            key = load_key()
            
            # Extract the message
            message = extract_message(selected_song, key)
            if message:
                print(f"\n✅ Secret message extracted: {message}")
            else:
                print("❌ No message found or error occurred!")
        else:
            print("Invalid choice!")
    except ValueError:
        print("Please enter a valid number!")

def main():
    """Main menu"""
    print("🎵 Welcome to Audio Steganography Tool! 🎵")
    print("This tool can hide secret messages in audio files.")
    
    while True:
        print("\n" + "="*50)
        print("📋 MAIN MENU")
        print("="*50)
        print("1. 📂 List Songs")
        print("2. 🔐 Embed Secret Message")
        print("3. 🔓 Extract Secret Message")
        print("4. ❌ Exit")
        print("="*50)
        
        choice = input("Enter your choice (1-4): ")
        
        if choice == '1':
            list_songs()
        elif choice == '2':
            embed_message_menu()
        elif choice == '3':
            extract_message_menu()
        elif choice == '4':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please enter 1, 2, 3, or 4.")

if __name__ == "__main__":
    main() 