# This file looks for new folders inside user uploads and converts them to reel if they are not already converted
import os
import subprocess

def validate_audio_file(audio_path):
    """Check if audio file is valid"""
    try:
        # Test if ffmpeg can read the audio file
        result = subprocess.run([
            'ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_format', audio_path
        ], capture_output=True, text=True, check=True)
        return True
    except subprocess.CalledProcessError:
        return False

def create_silent_audio(duration, output_path):
    """Create a silent audio track if no valid audio is found"""
    try:
        command = [
            'ffmpeg', '-y',
            '-f', 'lavfi',
            '-i', f'anullsrc=channel_layout=stereo:sample_rate=44100',
            '-t', str(duration),
            '-c:a', 'aac',
            output_path
        ]
        subprocess.run(command, check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError:
        return False

def create_reel(folder):
    # Use absolute paths
    base_dir = os.path.dirname(os.path.abspath(__file__))
    folder_path = os.path.join(base_dir, "user_uploads", folder)
    
    print(f"Looking for folder: {folder_path}")
    
    # Check if folder exists
    if not os.path.exists(folder_path):
        print(f"Error: Folder {folder_path} does not exist")
        return False
    
    # Check if input.txt exists
    input_txt_path = os.path.join(folder_path, "input.txt")
    if not os.path.exists(input_txt_path):
        print(f"Error: input.txt not found at {input_txt_path}")
        return False
    
    # Show existing input.txt contents
    print("Using existing input.txt with contents:")
    with open(input_txt_path, 'r') as f:
        content = f.read()
        print(content)
    
    # Handle audio file
    audio_file = os.path.join(folder_path, "audio.mp3")
    use_audio = False
    
    if os.path.exists(audio_file):
        print(f"Checking audio file: {audio_file}")
        if validate_audio_file(audio_file):
            print("Audio file is valid")
            use_audio = True
        else:
            print("Audio file is corrupted or invalid")
            # Create silent audio as fallback
            silent_audio = os.path.join(folder_path, "silent_audio.aac")
            if create_silent_audio(10, silent_audio):  # 10 seconds default
                print(f"Created silent audio: {silent_audio}")
                audio_file = silent_audio
                use_audio = True
            else:
                print("Failed to create silent audio, proceeding without audio")
                use_audio = False
    else:
        print("No audio file found, creating video without audio")
        use_audio = False
    
    # Create output directory
    output_dir = os.path.join(base_dir, "static", "reels")
    os.makedirs(output_dir, exist_ok=True)
    output_file = os.path.join(output_dir, f"{folder}.mp4")
    
    # Change to the folder directory so ffmpeg can find the files
    original_dir = os.getcwd()
    os.chdir(folder_path)
    
    try:
        # Build ffmpeg command based on whether we have audio
        if use_audio:
            command = [
                'ffmpeg', '-y',
                '-f', 'concat', '-safe', '0', '-i', 'input.txt',
                '-i', os.path.basename(audio_file),
                '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black',
                '-c:v', 'libx264', '-c:a', 'aac',
                '-shortest', '-r', '30', '-pix_fmt', 'yuv420p',
                output_file
            ]
        else:
            # Create video without audio
            command = [
                'ffmpeg', '-y',
                '-f', 'concat', '-safe', '0', '-i', 'input.txt',
                '-vf', 'scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:black',
                '-c:v', 'libx264',
                '-r', '30', '-pix_fmt', 'yuv420p',
                output_file
            ]
        
        print(f"Running from directory: {os.getcwd()}")
        print(f"FFmpeg command: {' '.join(command)}")
        
        # Run the command
        result = subprocess.run(command, check=True, capture_output=True, text=True)
        print(f"Successfully created reel: {output_file}")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"FFmpeg failed with return code: {e.returncode}")
        print(f"STDERR: {e.stderr}")
        print(f"STDOUT: {e.stdout}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False
    finally:
        # Always change back to original directory
        os.chdir(original_dir)

if __name__ == "__main__":
    folder = "testfile"
    success = create_reel(folder)
    if success:
        print("Reel creation completed successfully!")
    else:
        print("Reel creation failed!")
