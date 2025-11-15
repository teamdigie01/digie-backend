def load_html(base_url: str):
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>DIGIE API | Developer Portal</title>
        <meta name="description" content="DIGIE SaaS API Documentation - Comprehensive developer resources and interactive API explorer">
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        <style>
            :root {{
                --primary-gradient: linear-gradient(135deg, #6366f1 0%, #8b5cf6 50%, #d946ef 100%);
                --secondary-gradient: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
                --accent-color: #3b82f6;
                --text-primary: #ffffff;
                --text-secondary: rgba(255, 255, 255, 0.8);
                --text-muted: rgba(255, 255, 255, 0.6);
                --glass-bg: rgba(255, 255, 255, 0.05);
                --glass-border: rgba(255, 255, 255, 0.1);
                --hover-bg: rgba(255, 255, 255, 0.1);
                --shadow-sm: 0 2px 4px rgba(0, 0, 0, 0.1);
                --shadow-md: 0 8px 25px rgba(0, 0, 0, 0.15);
                --shadow-lg: 0 20px 40px rgba(0, 0, 0, 0.2);
                --border-radius: 16px;
                --transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
            }}

            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}

            html {{
                scroll-behavior: smooth;
            }}

            body {{
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                background: var(--primary-gradient);
                min-height: 100vh;
                color: var(--text-primary);
                line-height: 1.6;
                overflow-x: hidden;
            }}

            /* Animated background particles */
            .bg-particles {{
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                pointer-events: none;
                z-index: -1;
            }}

            .particle {{
                position: absolute;
                width: 2px;
                height: 2px;
                background: rgba(255, 255, 255, 0.3);
                border-radius: 50%;
                animation: float 20s infinite linear;
            }}

            @keyframes float {{
                0% {{
                    transform: translateY(100vh) scale(0);
                    opacity: 0;
                }}
                10% {{
                    opacity: 1;
                }}
                90% {{
                    opacity: 1;
                }}
                100% {{
                    transform: translateY(-100px) scale(1);
                    opacity: 0;
                }}
            }}

            .container {{
                max-width: 1200px;
                margin: 0 auto;
                padding: 2rem;
                min-height: 100vh;
                display: flex;
                flex-direction: column;
                justify-content: center;
                position: relative;
            }}

            .header {{
                text-align: center;
                margin-bottom: 4rem;
                animation: fadeInUp 0.8s ease-out;
            }}

            .logo {{
                font-size: clamp(2.5rem, 5vw, 4rem);
                font-weight: 700;
                margin-bottom: 0.5rem;
                background: linear-gradient(135deg, #ffffff, #e2e8f0);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                background-clip: text;
                letter-spacing: -0.02em;
            }}

            .tagline {{
                font-size: clamp(1.1rem, 2vw, 1.5rem);
                color: var(--text-secondary);
                margin-bottom: 1rem;
                font-weight: 500;
            }}

            .description {{
                font-size: clamp(1rem, 1.5vw, 1.125rem);
                color: var(--text-muted);
                max-width: 600px;
                margin: 0 auto;
                line-height: 1.7;
            }}

            .status-badge {{
                position: absolute;
                top: 2rem;
                right: 2rem;
                display: flex;
                align-items: center;
                gap: 0.5rem;
                background: var(--glass-bg);
                backdrop-filter: blur(20px);
                border: 1px solid var(--glass-border);
                border-radius: 50px;
                padding: 0.75rem 1.5rem;
                font-size: 0.875rem;
                font-weight: 500;
                animation: fadeInDown 0.8s ease-out 0.3s both;
            }}

            .status-dot {{
                width: 8px;
                height: 8px;
                background: #10b981;
                border-radius: 50%;
                animation: pulse 2s infinite;
            }}

            @keyframes pulse {{
                0%, 100% {{
                    opacity: 1;
                }}
                50% {{
                    opacity: 0.5;
                }}
            }}

            .docs-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
                gap: 2rem;
                margin-bottom: 4rem;
                animation: fadeInUp 0.8s ease-out 0.4s both;
            }}

            .doc-card {{
                background: var(--glass-bg);
                backdrop-filter: blur(20px);
                border: 1px solid var(--glass-border);
                border-radius: var(--border-radius);
                padding: 2.5rem;
                text-decoration: none;
                color: inherit;
                transition: var(--transition);
                position: relative;
                overflow: hidden;
                cursor: pointer;
                box-shadow: var(--shadow-md);
            }}

            .doc-card::before {{
                content: '';
                position: absolute;
                top: 0;
                left: -100%;
                width: 100%;
                height: 100%;
                background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.1), transparent);
                transition: var(--transition);
            }}

            .doc-card:hover::before {{
                left: 100%;
            }}

            .doc-card:hover {{
                transform: translateY(-8px) scale(1.02);
                background: var(--hover-bg);
                border-color: rgba(255, 255, 255, 0.2);
                box-shadow: var(--shadow-lg);
            }}

            .doc-card:focus {{
                outline: 2px solid var(--accent-color);
                outline-offset: 2px;
            }}

            .card-header {{
                display: flex;
                align-items: center;
                gap: 1rem;
                margin-bottom: 1.5rem;
            }}

            .doc-icon {{
                width: 3rem;
                height: 3rem;
                border-radius: 12px;
                display: flex;
                align-items: center;
                justify-content: center;
                font-size: 1.5rem;
                background: var(--glass-bg);
                border: 1px solid var(--glass-border);
            }}

            .swagger-icon {{
                background: linear-gradient(135deg, #85ea2d, #4caf50);
            }}

            .redoc-icon {{
                background: linear-gradient(135deg, #ff6b6b, #ee5a52);
            }}

            .doc-title {{
                font-size: 1.5rem;
                font-weight: 600;
                color: var(--text-primary);
                margin: 0;
            }}

            .doc-description {{
                color: var(--text-secondary);
                line-height: 1.6;
                margin-bottom: 1.5rem;
            }}

            .doc-features {{
                list-style: none;
                display: flex;
                flex-wrap: wrap;
                gap: 0.5rem;
            }}

            .feature-tag {{
                background: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px;
                padding: 0.25rem 0.75rem;
                font-size: 0.75rem;
                font-weight: 500;
                color: var(--text-muted);
            }}

            .api-info {{
                background: var(--glass-bg);
                backdrop-filter: blur(20px);
                border: 1px solid var(--glass-border);
                border-radius: var(--border-radius);
                padding: 2rem;
                animation: fadeInUp 0.8s ease-out 0.6s both;
            }}

            .api-info h3 {{
                font-size: 1.25rem;
                font-weight: 600;
                margin-bottom: 1.5rem;
                color: var(--text-primary);
            }}

            .info-grid {{
                display: grid;
                grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
                gap: 1.5rem;
            }}

            .info-item {{
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
            }}

            .info-label {{
                font-size: 0.875rem;
                font-weight: 500;
                color: var(--text-secondary);
                text-transform: uppercase;
                letter-spacing: 0.05em;
            }}

            .info-value {{
                font-family: 'JetBrains Mono', 'Fira Code', monospace;
                font-size: 0.9rem;
                color: var(--text-primary);
                background: rgba(0, 0, 0, 0.2);
                padding: 0.75rem;
                border-radius: 8px;
                border: 1px solid var(--glass-border);
                word-break: break-all;
            }}

            .footer {{
                text-align: center;
                margin-top: 4rem;
                padding-top: 2rem;
                border-top: 1px solid var(--glass-border);
                color: var(--text-muted);
                font-size: 0.875rem;
                animation: fadeInUp 0.8s ease-out 0.8s both;
            }}

            @keyframes fadeInUp {{
                from {{
                    opacity: 0;
                    transform: translateY(30px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            @keyframes fadeInDown {{
                from {{
                    opacity: 0;
                    transform: translateY(-30px);
                }}
                to {{
                    opacity: 1;
                    transform: translateY(0);
                }}
            }}

            @media (max-width: 768px) {{
                .container {{
                    padding: 1rem;
                }}

                .status-badge {{
                    position: static;
                    margin: 0 auto 2rem;
                    width: fit-content;
                }}

                .docs-grid {{
                    grid-template-columns: 1fr;
                    gap: 1.5rem;
                }}

                .doc-card {{
                    padding: 2rem;
                }}

                .info-grid {{
                    grid-template-columns: 1fr;
                }}
            }}

            @media (max-width: 480px) {{
                .doc-card {{
                    padding: 1.5rem;
                }}

                .card-header {{
                    flex-direction: column;
                    text-align: center;
                    gap: 1rem;
                }}
            }}

            /* Focus and accessibility improvements */
            .doc-card:focus-visible {{
                outline: 2px solid var(--accent-color);
                outline-offset: 4px;
            }}

            @media (prefers-reduced-motion: reduce) {{
                * {{
                    animation-duration: 0.01ms !important;
                    animation-iteration-count: 1 !important;
                    transition-duration: 0.01ms !important;
                }}
            }}
        </style>
    </head>
    <body>
        <div class="bg-particles" id="particles"></div>
        
        <div class="container">
            <div class="status-badge">
                <div class="status-dot"></div>
                <span>API v1.0.0 • Online</span>
            </div>

            <header class="header">
                <h1 class="logo">DIGIE</h1>
                <p class="tagline">Developer API Portal</p>
                <p class="description">
                    Comprehensive SaaS API documentation with interactive testing, detailed schemas, 
                    and integration guides. Choose your preferred documentation format below.
                </p>
            </header>

            <div class="docs-grid">
                <a href="/docs" class="doc-card" tabindex="0" role="button" aria-label="Open Swagger Interactive Documentation">
                    <div class="card-header">
                        <div class="doc-icon swagger-icon">🚀</div>
                        <h2 class="doc-title">Interactive Docs</h2>
                    </div>
                    <p class="doc-description">
                        Swagger UI provides a powerful interactive interface for testing API endpoints directly in your browser. 
                        Perfect for rapid prototyping and endpoint exploration.
                    </p>
                    <ul class="doc-features">
                        <li class="feature-tag">Live Testing</li>
                        <li class="feature-tag">Request Builder</li>
                        <li class="feature-tag">Response Preview</li>
                        <li class="feature-tag">Authentication</li>
                    </ul>
                </a>

                <a href="/redoc" class="doc-card" tabindex="0" role="button" aria-label="Open ReDoc Documentation">
                    <div class="card-header">
                        <div class="doc-icon redoc-icon">📚</div>
                        <h2 class="doc-title">ReDoc Reference</h2>
                    </div>
                    <p class="doc-description">
                        ReDoc generates beautiful, responsive documentation with detailed schemas and comprehensive 
                        API reference. Ideal for in-depth integration and development.
                    </p>
                    <ul class="doc-features">
                        <li class="feature-tag">Schema Explorer</li>
                        <li class="feature-tag">Code Samples</li>
                        <li class="feature-tag">Responsive Design</li>
                        <li class="feature-tag">Search & Filter</li>
                    </ul>
                </a>
            </div>

            <div class="api-info">
                <h3>API Connection Details</h3>
                <div class="info-grid">
                    <div class="info-item">
                        <div class="info-label">Base URL</div>
                        <div class="info-value">{base_url}/api/v1</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Health Endpoint</div>
                        <div class="info-value">{base_url}/health</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Authentication</div>
                        <div class="info-value">Bearer Token (JWT)</div>
                    </div>
                    <div class="info-item">
                        <div class="info-label">Content Type</div>
                        <div class="info-value">application/json</div>
                    </div>
                </div>
            </div>

            <footer class="footer">
                <p>DIGIE SaaS Platform • Built with FastAPI • Powered by modern web standards</p>
            </footer>
        </div>

        <script>
            // Create floating particles animation
            function createParticles() {{
                const particlesContainer = document.getElementById('particles');
                const particleCount = 20;

                for (let i = 0; i < particleCount; i++) {{
                    const particle = document.createElement('div');
                    particle.className = 'particle';
                    particle.style.left = Math.random() * 100 + '%';
                    particle.style.animationDelay = Math.random() * 20 + 's';
                    particle.style.animationDuration = (Math.random() * 10 + 10) + 's';
                    particlesContainer.appendChild(particle);
                }}
            }}

            // Enhanced keyboard navigation
            document.addEventListener('DOMContentLoaded', function() {{
                createParticles();
                
                // Add keyboard navigation for cards
                const cards = document.querySelectorAll('.doc-card');
                cards.forEach(card => {{
                    card.addEventListener('keydown', function(e) {{
                        if (e.key === 'Enter' || e.key === ' ') {{
                            e.preventDefault();
                            card.click();
                        }}
                    }});
                }});

                // Add smooth scroll behavior for better UX
                document.documentElement.style.scrollBehavior = 'smooth';
            }});

            // Add subtle parallax effect on mouse move
            document.addEventListener('mousemove', function(e) {{
                const cards = document.querySelectorAll('.doc-card');
                const x = e.clientX / window.innerWidth;
                const y = e.clientY / window.innerHeight;

                cards.forEach((card, index) => {{
                    const speed = (index + 1) * 0.5;
                    card.style.transform = `translate(${{x * speed}}px, ${{y * speed}}px)`;
                }});
            }});
        </script>
    </body>
    </html>
    """

    return html_content