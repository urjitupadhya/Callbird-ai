import { Howl } from 'howler';

interface AudioTrack {
  id: string;
  sound: Howl;
}

class AudioManager {
  private tracks: Map<string, AudioTrack> = new Map();
  private isMuted: boolean = true; // Start muted by default
  private currentBgMusic: Howl | null = null;

  constructor() {
    // Initialize audio tracks
    this.initializeTracks();
  }

  private initializeTracks() {
    // Background ambient music (using online royalty-free audio as placeholder)
    // Replace with your own audio files later
    this.tracks.set('ambient', {
      id: 'ambient',
      sound: new Howl({
        src: ['https://cdn.pixabay.com/download/audio/2022/05/27/audio_1808fbf07a.mp3'], // Ambient space music
        loop: true,
        volume: 0.15,
        html5: true,
      }),
    });

    // Button hover sound
    this.tracks.set('hover', {
      id: 'hover',
      sound: new Howl({
        src: ['https://cdn.pixabay.com/download/audio/2021/08/04/audio_0625c1539c.mp3'], // Subtle click
        volume: 0.3,
        html5: true,
      }),
    });

    // Button click sound
    this.tracks.set('click', {
      id: 'click',
      sound: new Howl({
        src: ['https://cdn.pixabay.com/download/audio/2022/03/15/audio_c610217f0c.mp3'], // Soft click
        volume: 0.4,
        html5: true,
      }),
    });

    // Scene transition whoosh
    this.tracks.set('whoosh', {
      id: 'whoosh',
      sound: new Howl({
        src: ['https://cdn.pixabay.com/download/audio/2022/03/24/audio_74ca1c2b84.mp3'], // Whoosh
        volume: 0.2,
        html5: true,
      }),
    });

    // Success/completion sound
    this.tracks.set('success', {
      id: 'success',
      sound: new Howl({
        src: ['https://cdn.pixabay.com/download/audio/2021/08/04/audio_12b0c7443c.mp3'], // Success chime
        volume: 0.35,
        html5: true,
      }),
    });
  }

  // Start background music
  startAmbient() {
    if (this.isMuted) return;
    
    const ambient = this.tracks.get('ambient');
    if (ambient && !ambient.sound.playing()) {
      this.currentBgMusic = ambient.sound;
      ambient.sound.play();
      ambient.sound.fade(0, 0.15, 2000); // Fade in over 2 seconds
    }
  }

  // Stop background music
  stopAmbient() {
    const ambient = this.tracks.get('ambient');
    if (ambient && ambient.sound.playing()) {
      ambient.sound.fade(0.15, 0, 1000); // Fade out
      setTimeout(() => ambient.sound.stop(), 1000);
    }
  }

  // Play a sound effect
  play(trackId: string) {
    if (this.isMuted) return;
    
    const track = this.tracks.get(trackId);
    if (track) {
      track.sound.play();
    }
  }

  // Toggle mute/unmute
  toggleMute(): boolean {
    this.isMuted = !this.isMuted;
    
    if (this.isMuted) {
      this.stopAmbient();
      // Mute all tracks
      this.tracks.forEach(track => {
        track.sound.volume(0);
      });
    } else {
      // Restore volumes
      this.tracks.get('ambient')?.sound.volume(0.15);
      this.tracks.get('hover')?.sound.volume(0.3);
      this.tracks.get('click')?.sound.volume(0.4);
      this.tracks.get('whoosh')?.sound.volume(0.2);
      this.tracks.get('success')?.sound.volume(0.35);
      
      this.startAmbient();
    }
    
    return this.isMuted;
  }

  // Get current mute state
  isSoundMuted(): boolean {
    return this.isMuted;
  }

  // Set master volume
  setMasterVolume(volume: number) {
    const clampedVolume = Math.max(0, Math.min(1, volume));
    this.tracks.forEach(track => {
      const baseVolume = track.id === 'ambient' ? 0.15 : 
                        track.id === 'hover' ? 0.3 :
                        track.id === 'click' ? 0.4 :
                        track.id === 'whoosh' ? 0.2 : 0.35;
      track.sound.volume(baseVolume * clampedVolume);
    });
  }
}

// Singleton instance
export const audioManager = new AudioManager();

// Export for use in components
export default audioManager;
