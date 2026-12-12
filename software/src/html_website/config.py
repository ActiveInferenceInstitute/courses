"""Configuration for HTML website generation."""

# Default course name used when none is specified
DEFAULT_COURSE_NAME: str = "Active Inference"

# Default CSS for grayscale website with sidebar
DEFAULT_CSS = """
:root {
    --sidebar-width: 280px;
    --header-height: 60px;
    --primary-color: #2c2c2c;
    --accent-color: #666;
    --bg-color: #f5f5f5;
    --text-color: #333;
    --border-color: #ddd;
    --hover-bg: #e9e9e9;
    --section-bg: #fff;
    --resizer-width: 8px;
}

* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    line-height: 1.6;
    color: var(--text-color);
    background-color: var(--bg-color);
    height: 100vh;
    overflow: hidden;
}

/* App Layout */
.app-container {
    display: flex;
    height: 100vh;
    width: 100%;
}

/* Sidebar Styles */
.sidebar {
    width: var(--sidebar-width);
    background-color: #fff;
    border-right: 1px solid var(--border-color);
    display: flex;
    flex-direction: column;
    flex-shrink: 0;
    transition: width 0.1s;
    height: 100%;
    overflow: hidden;
    position: relative;
    z-index: 100;
}

.sidebar-header {
    padding: 20px;
    background-color: var(--primary-color);
    color: #fff;
    flex-shrink: 0;
}

.sidebar-header h1 {
    font-size: 1.2em;
    margin-bottom: 5px;
}

.sidebar-header p {
    font-size: 0.9em;
    color: #ccc;
    margin: 0;
}

.sidebar-nav {
    flex: 1;
    overflow-y: auto;
    padding: 10px 0;
}

.nav-group {
    margin-bottom: 20px;
}

.nav-group-title {
    padding: 5px 20px;
    font-size: 0.85em;
    text-transform: uppercase;
    color: #888;
    font-weight: 600;
    letter-spacing: 0.5px;
}

.nav-link {
    display: block;
    padding: 10px 20px;
    color: var(--text-color);
    text-decoration: none;
    transition: all 0.2s;
    border-left: 3px solid transparent;
}

.nav-link:hover {
    background-color: var(--hover-bg);
    color: #000;
}

.nav-link.active {
    background-color: var(--hover-bg);
    border-left-color: var(--primary-color);
    font-weight: 600;
}

.sidebar-footer {
    padding: 15px;
    border-top: 1px solid var(--border-color);
    font-size: 0.8em;
    text-align: center;
    color: #888;
    background-color: #fafafa;
}

/* Resizer Handle */
.resizer {
    width: var(--resizer-width);
    background-color: var(--border-color);
    cursor: col-resize;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    transition: background-color 0.2s;
    position: relative;
    z-index: 101;
}

.resizer:hover, .resizer.resizing {
    background-color: var(--accent-color);
}

.resizer::after {
    content: "||";
    color: #fff;
    font-size: 10px;
    opacity: 0;
    transition: opacity 0.2s;
}

.resizer:hover::after, .resizer.resizing::after {
    opacity: 1;
}

/* Main Content Area */
.main-content {
    flex: 1;
    height: 100vh;
    overflow-y: auto;
    padding: 0;
    display: flex;
    flex-direction: column;
    min-width: 400px; /* Minimum width for readability */
}

/* Mobile Header (visible only on mobile) */
.mobile-header {
    display: none;
    background-color: var(--primary-color);
    color: #fff;
    padding: 15px;
    align-items: center;
    justify-content: space-between;
    flex-shrink: 0;
}

.mobile-menu-btn {
    background: none;
    border: none;
    color: #fff;
    font-size: 1.5em;
    cursor: pointer;
    padding: 5px;
}

/* Content Container */
.content-wrapper {
    max-width: 1000px;
    margin: 0 auto;
    padding: 40px;
    width: 100%;
    flex: 1;
}

/* Section Styling */
section {
    background-color: var(--section-bg);
    padding: 30px;
    margin-bottom: 40px;
    border-radius: 8px;
    box-shadow: 0 2px 10px rgba(0,0,0,0.05);
    border: 1px solid var(--border-color);
    scroll-margin-top: 20px; /* Offset for scroll to link */
}

.section-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-bottom: 15px;
    margin-bottom: 20px;
    border-bottom: 2px solid var(--border-color);
    cursor: pointer;
    user-select: none;
}

.section-header h2 {
    margin: 0;
    color: var(--primary-color);
    font-size: 1.8em;
}

.section-controls {
    display: flex;
    align-items: center;
    gap: 15px;
}

.collapse-toggle {
    background: none;
    border: none;
    font-size: 1.2em;
    color: var(--accent-color);
    cursor: pointer;
    transition: transform 0.3s;
    width: 30px;
    height: 30px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
}

.collapse-toggle:hover {
    background-color: var(--hover-bg);
    color: var(--primary-color);
}

.collapse-toggle.collapsed {
    transform: rotate(-90deg);
}

.section-content {
    transition: max-height 0.4s ease-in-out, opacity 0.4s ease-in-out, margin 0.4s;
    overflow: hidden;
    opacity: 1;
}

.section-content.collapsed {
    max-height: 0 !important;
    opacity: 0;
    margin: 0;
    padding: 0;
}

/* Keep wide comparison tables scrollable inside collapsible sections. */
.section-content table {
    display: block;
    max-width: 100%;
    overflow-x: auto;
    border-collapse: collapse;
    margin-bottom: 1.25em;
}

.section-content th,
.section-content td {
    border: 1px solid var(--border-color);
    padding: 0.5em;
    vertical-align: top;
}

.section-content th {
    background: var(--hover-bg);
}

/* Typography & Elements */
h3 {
    margin: 25px 0 15px;
    color: #444;
    font-size: 1.4em;
    border-bottom: 1px solid #eee;
    padding-bottom: 8px;
}

p {
    margin-bottom: 1.25em;
    color: #444;
}

ul, ol {
    margin: 0 0 20px 30px;
}

li {
    margin-bottom: 8px;
}

.code-block {
    background-color: #f8f8f8;
    border: 1px solid #eee;
    padding: 15px;
    border-radius: 5px;
    overflow-x: auto;
    font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
    font-size: 0.9em;
    margin: 15px 0;
}

/* Audio Player */
.audio-section {
    background-color: #f8f9fa;
    padding: 15px;
    border-radius: 8px;
    border-left: 4px solid var(--accent-color);
    margin: 20px 0;
}

audio {
    width: 100%;
    margin-top: 10px;
}

/* Questions & Interactive Elements */
.question-container {
    background-color: #fafafa;
    border: 1px solid var(--border-color);
    padding: 25px;
    border-radius: 8px;
    margin: 25px 0;
    transition: transform 0.2s, box-shadow 0.2s;
}

.question-container:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}

.question-header {
    display: flex;
    justify-content: space-between;
    margin-bottom: 15px;
    align-items: baseline;
}

.question-type-badge {
    background-color: var(--accent-color);
    color: #fff;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 0.75em;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    font-weight: 600;
}

/* Dark Mode Toggle */
.dark-mode-toggle {
    background: none;
    border: 2px solid currentColor;
    border-radius: 20px;
    padding: 6px 12px;
    font-size: 0.85em;
    font-weight: 600;
    cursor: pointer;
    color: inherit;
    transition: all 0.2s;
    white-space: nowrap;
}

.dark-mode-toggle:hover {
    background-color: rgba(255,255,255,0.1);
}

/* Global Controls */
.global-controls {
    display: flex;
    gap: 10px;
    margin-bottom: 20px;
    justify-content: flex-end;
}

.global-btn {
    padding: 8px 16px;
    border: 1px solid var(--border-color);
    background-color: #fff;
    border-radius: 4px;
    cursor: pointer;
    font-size: 0.9em;
    transition: all 0.2s;
    color: var(--text-color);
}

.global-btn:hover {
    background-color: var(--hover-bg);
    border-color: #bbb;
}

/* Dark Mode Variables */
body.dark-mode {
    --bg-color: #1a1a1a;
    --text-color: #e0e0e0;
    --section-bg: #252525;
    --border-color: #333;
    --hover-bg: #333;
    --primary-color: #000;
    --accent-color: #888;
}

body.dark-mode .sidebar {
    background-color: #1e1e1e;
}

body.dark-mode .nav-link:hover {
    color: #fff;
}

body.dark-mode .nav-link.active {
    background-color: #333;
    border-left-color: #fff;
}

body.dark-mode .sidebar-footer {
    background-color: #1a1a1a;
}

body.dark-mode .section-header h2 {
    color: #fff;
}

body.dark-mode .code-block {
    background-color: #2a2a2a;
    border-color: #444;
}

body.dark-mode .audio-section {
    background-color: #2a2a2a;
    border-left-color: #666;
}

body.dark-mode .global-btn {
    background-color: #2a2a2a;
    color: #e0e0e0;
    border-color: #444;
}

body.dark-mode .global-btn:hover {
    background-color: #333;
    border-color: #666;
}

body.dark-mode .question-container {
    background-color: #2a2a2a;
    border-color: #444;
}

body.dark-mode .question-container:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
}

/* Responsive Styles */
@media (max-width: 768px) {
    .app-container {
        flex-direction: column;
    }

    .sidebar {
        position: fixed;
        left: -100%;
        top: 0;
        bottom: 0;
        width: 80%;
        max-width: 300px;
        transition: left 0.3s ease;
        box-shadow: 2px 0 10px rgba(0,0,0,0.2);
    }

    .sidebar.open {
        left: 0;
    }

    .sidebar-overlay {
        display: none;
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0,0,0,0.5);
        z-index: 99;
    }

    .sidebar.open + .sidebar-overlay {
        display: block;
    }

    .resizer {
        display: none;
    }

    .mobile-header {
        display: flex;
    }

    .main-content {
        min-width: 0;
        width: 100%;
    }

    .content-wrapper {
        padding: 20px 15px;
    }

    section {
        padding: 20px;
    }
}
/* Quiz & Interactive Styles */
.quiz-container {
    background-color: #fafafa;
    border: 1px solid var(--border-color);
    padding: 25px;
    border-radius: 8px;
    margin: 25px 0;
}

.multiple-choice-option {
    padding: 10px 15px;
    margin-bottom: 8px;
    background-color: #fff;
    border: 1px solid var(--border-color);
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;
    list-style: none;
    display: flex;
    align-items: center;
    gap: 10px;
}

.multiple-choice-option:hover {
    background-color: var(--hover-bg);
    border-color: #ccc;
}

.multiple-choice-option.selected {
    background-color: #e3f2fd;
    border-color: #2196f3;
}

.multiple-choice-option.correct {
    background-color: #e8f5e9;
    border-color: #4caf50;
    color: #2e7d32;
}

.multiple-choice-option.incorrect {
    background-color: #ffebee;
    border-color: #f44336;
    color: #c62828;
}

.true-false-buttons {
    display: flex;
    gap: 15px;
    margin: 15px 0;
}

.true-false-btn {
    padding: 10px 30px;
    border: 1px solid var(--border-color);
    background-color: #fff;
    border-radius: 20px;
    cursor: pointer;
    transition: all 0.2s;
    font-size: 1em;
}

.true-false-btn.selected {
    background-color: var(--primary-color);
    color: #fff;
    border-color: var(--primary-color);
}

.true-false-btn.correct {
    background-color: #4caf50;
    color: #fff;
    border-color: #4caf50;
}

.true-false-btn.incorrect {
    background-color: #f44336;
    color: #fff;
    border-color: #f44336;
}

.free-response-textarea {
    width: 100%;
    height: 120px;
    padding: 15px;
    border: 1px solid var(--border-color);
    border-radius: 8px;
    font-family: inherit;
    resize: vertical;
    margin: 15px 0 5px;
}

.char-count {
    font-size: 0.85em;
    color: #888;
    text-align: right;
    margin-bottom: 15px;
}

.matching-container {
    background-color: #fff;
    padding: 20px;
    border-radius: 8px;
    border: 1px solid var(--border-color);
    margin: 15px 0;
}

.matching-item {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 15px;
    align-items: center;
    padding-bottom: 15px;
    border-bottom: 1px solid #eee;
}

.matching-item:last-child {
    border-bottom: none;
    margin-bottom: 0;
    padding-bottom: 0;
}

.matching-term {
    font-weight: 600;
}

.matching-select {
    padding: 8px;
    border-radius: 4px;
    border: 1px solid var(--border-color);
    width: 100%;
}

.check-question-btn {
    background-color: var(--accent-color);
    color: #fff;
    border: none;
    padding: 10px 20px;
    border-radius: 20px;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 0.2s;
    margin-top: 15px;
}

.check-question-btn:hover {
    background-color: var(--primary-color);
}

.question-feedback {
    margin-top: 15px;
    padding: 15px;
    border-radius: 6px;
    display: none;
    font-size: 0.95em;
}

.question-feedback.show {
    display: block;
    animation: fadeIn 0.3s ease;
}

.question-feedback.correct {
    background-color: #e8f5e9;
    color: #2e7d32;
    border: 1px solid #a5d6a7;
}

.question-feedback.incorrect {
    background-color: #ffebee;
    color: #c62828;
    border: 1px solid #ef9a9a;
}

.question-feedback.info {
    background-color: #e3f2fd;
    color: #0d47a1;
    border: 1px solid #90caf9;
}

.questions-progress {
    background-color: #fff;
    padding: 15px 20px;
    border-radius: 8px;
    border: 1px solid var(--border-color);
    margin-bottom: 30px;
}

.progress-bar {
    height: 12px;
    background-color: #eee;
    border-radius: 6px;
    overflow: hidden;
    margin-top: 10px;
}

.progress-fill {
    height: 100%;
    background-color: #4caf50;
    transition: width 0.5s ease;
    font-size: 9px;
    color: #fff;
    display: flex;
    align-items: center;
    justify-content: center;
}

@keyframes fadeIn {
    from { opacity: 0; transform: translateY(-5px); }
    to { opacity: 1; transform: translateY(0); }
}
"""


# HTML template with sidebar structure
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title} - {course_name}</title>
    <style>
        {css}
    </style>
</head>
<body>
    <div class="app-container">
        <!-- Sidebar Navigation -->
        <nav class="sidebar" id="sidebar">
            <div class="sidebar-header">
                <h1>{course_name}</h1>
                <p>{title}</p>
                <div style="margin-top: 15px;">
                    <button class="dark-mode-toggle" onclick="toggleDarkMode()">
                        Theme: Light
                    </button>
                </div>
            </div>
            
            <div class="sidebar-nav" id="sidebar-nav">
                <!-- Navigation links will be injected here -->
                {sidebar_content}
            </div>

            <div class="sidebar-footer">
                &copy; Active Inference Institute 2026
            </div>
        </nav>
        
        <!-- Mobile Overlay -->
        <div class="sidebar-overlay" onclick="toggleSidebar()"></div>

        <!-- Resizer Handle -->
        <div class="resizer" id="resizer"></div>

        <!-- Main Content -->
        <main class="main-content" id="main-content">
            <!-- Mobile Header -->
            <header class="mobile-header">
                <button class="mobile-menu-btn" onclick="toggleSidebar()" aria-label="Toggle Menu">
                    ☰
                </button>
                <h2>{title}</h2>
                <button class="dark-mode-toggle" onclick="toggleDarkMode()" style="font-size: 0.8em; padding: 4px 8px;">
                    Theme
                </button>
            </header>

            <div class="content-wrapper">
                <div class="global-controls">
                    <button class="global-btn" onclick="collapseAll()">Collapse All</button>
                    <button class="global-btn" onclick="expandAll()">Expand All</button>
                </div>

                {content}
            </div>
            
            <a href="#" class="back-to-top" id="back-to-top" title="Back to top" onclick="scrollToTop(); return false;">↑</a>
        </main>
    </div>

    <script>
        {javascript}
    </script>
</body>
</html>
"""
