// Test Indian Voice Matching Logic against macOS system voices

const mockMacVoices = [
    { name: 'Soumya', lang: 'kn_IN' },
    { name: 'Aman', lang: 'en_IN' },
    { name: 'Geeta', lang: 'te_IN' },
    { name: 'Lekha', lang: 'hi_IN' },
    { name: 'Piya', lang: 'bn_IN' },
    { name: 'Rishi', lang: 'en_IN' },
    { name: 'Tara', lang: 'en_IN' },
    { name: 'Vani', lang: 'ta_IN' },
    { name: 'Samantha', lang: 'en_US' },
    { name: 'Alex', lang: 'en_US' },
    { name: 'Daniel', lang: 'en_GB' }
];

const indianPersonas = [
    { id: 'priya', name: 'Priya (प्रिया)', gender: 'Female', language: 'Hindi', lang_code: 'hi-IN', accent: 'Indian / Delhi', flag: '🇮🇳' },
    { id: 'aarav', name: 'Aarav (आरव)', gender: 'Male', language: 'Hindi', lang_code: 'hi-IN', accent: 'Indian / Mumbai', flag: '🇮🇳' },
    { id: 'ananya', name: 'Ananya (अनन्या)', gender: 'Female', language: 'Hindi', lang_code: 'hi-IN', accent: 'Indian / Bengaluru', flag: '🇮🇳' },
    { id: 'vikram', name: 'Vikram (विक्रम)', gender: 'Male', language: 'Hindi', lang_code: 'hi-IN', accent: 'Indian / Delhi', flag: '🇮🇳' },
    { id: 'maya', name: 'Maya', gender: 'Female', language: 'English', lang_code: 'en-IN', accent: 'Indian English', flag: '🇮🇳' }
];

function findBestVoiceMatch(voice, availVoices) {
    if (!availVoices || availVoices.length === 0) return null;
    const langCode = (voice.lang_code || 'en-US').toLowerCase();
    const isMale = voice.gender === 'Male';
    const isFemale = voice.gender === 'Female';

    const isIndianPersona = voice.flag === '🇮🇳' || 
                            (voice.accent && voice.accent.toLowerCase().includes('indian')) || 
                            (voice.language && voice.language.toLowerCase() === 'hindi') || 
                            (voice.lang_code && (voice.lang_code.toLowerCase().includes('in') || voice.lang_code.toLowerCase().startsWith('hi')));

    if (isIndianPersona) {
        const indianVoices = availVoices.filter(v => {
            const lang = (v.lang || '').toLowerCase().replace('_', '-');
            const name = (v.name || '').toLowerCase();
            return lang.includes('-in') || lang.startsWith('hi') ||
                   ['aman', 'rishi', 'tara', 'lekha', 'veena', 'aditi', 'ravi', 'kalpana', 'neerja', 'heera', 'soumya', 'vani', 'geeta', 'piya'].some(n => name.includes(n));
        });

        if (isMale) {
            let maleIndian = null;
            if (voice.id === 'vikram') {
                maleIndian = indianVoices.find(v => v.name.toLowerCase().includes('rishi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('ravi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('aman'));
            } else {
                maleIndian = indianVoices.find(v => v.name.toLowerCase().includes('aman')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('rishi')) ||
                             indianVoices.find(v => v.name.toLowerCase().includes('ravi'));
            }

            if (!maleIndian) {
                const knownFemale = ['lekha', 'tara', 'veena', 'aditi', 'kalpana', 'neerja', 'heera', 'soumya', 'vani', 'geeta', 'piya', 'female', 'samantha'];
                maleIndian = indianVoices.find(v => !knownFemale.some(k => v.name.toLowerCase().includes(k)));
            }

            if (!maleIndian) {
                const maleNames = ['daniel', 'alex', 'oliver', 'tom', 'george', 'david', 'mark', 'fred', 'male'];
                maleIndian = availVoices.find(v => maleNames.some(m => (v.name || '').toLowerCase().includes(m)));
            }
            if (maleIndian) return maleIndian;
        } else if (isFemale) {
            if (voice.id === 'priya') {
                const hindiFem = indianVoices.find(v => v.name.toLowerCase().includes('lekha') || v.name.toLowerCase().includes('kalpana') || (v.lang && v.lang.toLowerCase().startsWith('hi')));
                if (hindiFem) return hindiFem;
            } else if (voice.id === 'ananya') {
                const techFem = indianVoices.find(v => v.name.toLowerCase().includes('tara') || v.name.toLowerCase().includes('veena') || v.name.toLowerCase().includes('aditi') || v.name.toLowerCase().includes('neerja'));
                if (techFem) return techFem;
            } else if (voice.id === 'maya') {
                const globalFem = indianVoices.find(v => v.name.toLowerCase().includes('tara') || v.name.toLowerCase().includes('neerja') || v.name.toLowerCase().includes('veena'));
                if (globalFem) return globalFem;
            }

            const femIndian = indianVoices.find(v => ['lekha', 'tara', 'veena', 'aditi', 'kalpana', 'neerja', 'soumya', 'vani', 'female'].some(k => v.name.toLowerCase().includes(k)));
            if (femIndian) return femIndian;
        }
    }

    return availVoices[0];
}

console.log("=== RESULTS ===");
indianPersonas.forEach(p => {
    const matched = findBestVoiceMatch(p, mockMacVoices);
    console.log(`${p.id.padEnd(8)} (${p.gender.padEnd(6)}) -> ${matched ? matched.name + ' (' + matched.lang + ')' : 'NONE'}`);
});
