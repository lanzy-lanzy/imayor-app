/**
 * iMayor Theme System
 * Government-compliant theming with accessibility support
 */

const THEMES = {
    // 1. Classic Government (Default) - Maximum trust & familiarity
    'classic': {
        name: 'Classic Government',
        description: 'Official and trustworthy',
        recommended: true,
        isDark: false,
        colors: {
            primary: {
                50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe', 300: '#93c5fd',
                400: '#60a5fa', 500: '#2563eb', 600: '#1d4ed8', 700: '#1e40af',
                800: '#1e3a8a', 900: '#172554'
            },
            accent: {
                50: '#f0fdf4', 100: '#dcfce7', 200: '#bbf7d0', 300: '#86efac',
                400: '#4ade80', 500: '#22c55e', 600: '#16a34a', 700: '#15803d',
                800: '#166534', 900: '#14532d'
            },
            background: '#f9fafb',
            surface: '#ffffff',
            sidebar: '#1e293b',
            sidebarText: '#e2e8f0',
            text: '#1f2937',
            textMuted: '#6b7280',
            border: '#e5e7eb',
            inputBg: '#ffffff'
        }
    },
    
    // 2. Service Green - Welfare & citizen-first services
    'service-green': {
        name: 'Service Green',
        description: 'Calm and helpful',
        recommended: false,
        isDark: false,
        colors: {
            primary: {
                50: '#f0fdf4', 100: '#dcfce7', 200: '#bbf7d0', 300: '#86efac',
                400: '#4ade80', 500: '#16a34a', 600: '#15803d', 700: '#166534',
                800: '#14532d', 900: '#052e16'
            },
            accent: {
                50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe', 300: '#93c5fd',
                400: '#60a5fa', 500: '#3b82f6', 600: '#2563eb', 700: '#1d4ed8',
                800: '#1e40af', 900: '#1e3a8a'
            },
            background: '#f9fafb',
            surface: '#ffffff',
            sidebar: '#14532d',
            sidebarText: '#dcfce7',
            text: '#1f2937',
            textMuted: '#6b7280',
            border: '#d1fae5',
            inputBg: '#ffffff'
        }
    },
    
    // 3. Modern Light - Clean, contemporary look
    'modern-light': {
        name: 'Modern Light',
        description: 'Clean and professional',
        recommended: false,
        isDark: false,
        colors: {
            primary: {
                50: '#f0fdfa', 100: '#ccfbf1', 200: '#99f6e4', 300: '#5eead4',
                400: '#2dd4bf', 500: '#14b8a6', 600: '#0d9488', 700: '#0f766e',
                800: '#115e59', 900: '#134e4a'
            },
            accent: {
                50: '#eff6ff', 100: '#dbeafe', 200: '#bfdbfe', 300: '#93c5fd',
                400: '#60a5fa', 500: '#1e40af', 600: '#1e3a8a', 700: '#172554',
                800: '#1e293b', 900: '#0f172a'
            },
            background: '#f8fafc',
            surface: '#ffffff',
            sidebar: '#0f766e',
            sidebarText: '#ccfbf1',
            text: '#334155',
            textMuted: '#64748b',
            border: '#e2e8f0',
            inputBg: '#ffffff'
        }
    },
    
    // 4. Dark Mode - Eye comfort & battery saving
    'dark': {
        name: 'Dark Mode',
        description: 'Easy on the eyes',
        recommended: false,
        isDark: true,
        colors: {
            primary: {
                50: '#1e3a5f', 100: '#1e4976', 200: '#1e588d', 300: '#3b82f6',
                400: '#60a5fa', 500: '#60a5fa', 600: '#3b82f6', 700: '#2563eb',
                800: '#1d4ed8', 900: '#1e40af'
            },
            accent: {
                50: '#14532d', 100: '#166534', 200: '#15803d', 300: '#16a34a',
                400: '#22c55e', 500: '#4ade80', 600: '#86efac', 700: '#bbf7d0',
                800: '#dcfce7', 900: '#f0fdf4'
            },
            background: '#111827',
            surface: '#1f2937',
            sidebar: '#0f172a',
            sidebarText: '#e2e8f0',
            text: '#f9fafb',
            textMuted: '#9ca3af',
            border: '#374151',
            inputBg: '#374151'
        }
    },
    
    // 5. High Contrast - Accessibility for visually impaired users
    'high-contrast': {
        name: 'High Contrast',
        description: 'Maximum visibility',
        recommended: false,
        isDark: true,
        colors: {
            primary: {
                50: '#fefce8', 100: '#fef9c3', 200: '#fef08a', 300: '#fde047',
                400: '#facc15', 500: '#eab308', 600: '#ca8a04', 700: '#a16207',
                800: '#854d0e', 900: '#713f12'
            },
            accent: {
                50: '#dbeafe', 100: '#bfdbfe', 200: '#93c5fd', 300: '#60a5fa',
                400: '#3b82f6', 500: '#2563eb', 600: '#1d4ed8', 700: '#1e40af',
                800: '#1e3a8a', 900: '#172554'
            },
            background: '#000000',
            surface: '#171717',
            sidebar: '#000000',
            sidebarText: '#ffffff',
            text: '#ffffff',
            textMuted: '#d4d4d4',
            border: '#525252',
            inputBg: '#262626'
        }
    }
};

// Theme Manager Class
class ThemeManager {
    constructor() {
        this.currentTheme = 'classic';
        this.initialized = false;
    }
    
    init() {
        if (this.initialized) return;
        this.initialized = true;
        
        // Get theme from data attribute, localStorage, or system preference
        const htmlTheme = document.documentElement.dataset.theme;
        const savedTheme = localStorage.getItem('imayor-theme');
        const systemTheme = this.detectSystemPreference();
        
        // Priority: localStorage > data-theme attribute > system preference
        const themeToApply = savedTheme || (htmlTheme && htmlTheme !== 'classic' ? htmlTheme : null) || systemTheme;
        
        this.apply(themeToApply || 'classic');
        
        // Listen for system preference changes
        if (window.matchMedia) {
            window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
                if (!localStorage.getItem('imayor-theme')) {
                    this.apply(e.matches ? 'dark' : 'classic');
                }
            });
        }
    }
    
    detectSystemPreference() {
        if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
            return 'dark';
        }
        return 'classic';
    }
    
    apply(themeId) {
        const theme = THEMES[themeId];
        if (!theme) {
            console.warn(`Theme "${themeId}" not found, using classic`);
            themeId = 'classic';
        }
        
        this.currentTheme = themeId;
        const colors = THEMES[themeId].colors;
        const isDark = THEMES[themeId].isDark;
        
        const root = document.documentElement;
        
        // Set theme data attribute
        root.dataset.theme = themeId;
        
        // Set primary colors
        Object.entries(colors.primary).forEach(([shade, value]) => {
            root.style.setProperty(`--color-primary-${shade}`, value);
        });
        
        // Set accent colors
        Object.entries(colors.accent).forEach(([shade, value]) => {
            root.style.setProperty(`--color-accent-${shade}`, value);
        });
        
        // Set semantic colors
        root.style.setProperty('--color-background', colors.background);
        root.style.setProperty('--color-surface', colors.surface);
        root.style.setProperty('--color-sidebar', colors.sidebar);
        root.style.setProperty('--color-sidebar-text', colors.sidebarText);
        root.style.setProperty('--color-text', colors.text);
        root.style.setProperty('--color-text-muted', colors.textMuted);
        root.style.setProperty('--color-border', colors.border);
        root.style.setProperty('--color-input-bg', colors.inputBg);
        
        // Add/remove dark mode class
        if (isDark) {
            root.classList.add('dark');
            document.body.classList.add('dark');
        } else {
            root.classList.remove('dark');
            document.body.classList.remove('dark');
        }
        
        // Save to localStorage
        localStorage.setItem('imayor-theme', themeId);
        
        // Dispatch event for other components
        window.dispatchEvent(new CustomEvent('themechange', { detail: { theme: themeId, isDark: isDark } }));
        
        console.log(`Theme applied: ${themeId}`);
    }
    
    getTheme(themeId) {
        return THEMES[themeId] || THEMES['classic'];
    }
    
    getAllThemes() {
        return Object.entries(THEMES).map(([id, theme]) => ({
            id,
            ...theme
        }));
    }
    
    getCurrentTheme() {
        return this.currentTheme;
    }
    
    isDarkMode() {
        return THEMES[this.currentTheme]?.isDark || false;
    }
}

// Create theme manager instance
const themeManager = new ThemeManager();

// Initialize when DOM is ready
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => themeManager.init());
} else {
    themeManager.init();
}

// Export for use in other scripts
window.themeManager = themeManager;
window.THEMES = THEMES;
