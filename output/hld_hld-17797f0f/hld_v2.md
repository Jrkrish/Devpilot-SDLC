# High-Level Design Document

## 1. Executive Summary

### 1.1 Purpose & Scope
This High-Level Design (HLD) document outlines the architecture for a client-side, browser-based Snake game. The scope includes core game mechanics (movement, collision, growth), real-time rendering, input handling, game instructions display, over/restart states, and localized scoring.

### 1.2 Business Drivers & Objectives
* Provide a smooth and predictable game experience.
* Motivate players through progressive challenge and real-time scoring.
* Ensure easy onboarding through clear instructions.
* Deliver a responsive grid-based casual game requiring zero infrastructure budget.

### 1.3 Key Stakeholders
* End Users / Players
* Lead Architect
* Product Owner
* Developer Team

### 1.4 Architecture Principles
* **Client-First Execution:** Execute heavily on the client (browser) using Canvas or CSS grid.
* **Zero Backend Dependency:** Operate as a standalone application to minimize latency and hosting costs.
* **Separation of Concerns:** Isolate game loop, state management, rendering, and UI overlays.
* **Stateless Restartability:** Fast, in-memory restarts without page recaches.

## 2. System Context

### 2.1 System Context Diagram
```mermaid
graph TD
    User([Player]) -->|Plays Game| App[Browser Game SPA]
    App -->|Reads/Writes High Scores| Storage[(Browser LocalStorage)]
    App -->|Fetches Static Assets| CDN[CDN / Vercel]
```

### 2.2 Explanation
The system boundary is strictly within the client device. The Player interacts with the Browser Game SPA via keyboard inputs. The SPA retrieves static assets (HTML, CSS, JS) from a CDN and persistently stores high scores across sessions using native browser `LocalStorage`.

## 3. Application Architecture

### 3.1 Architecture Overview Diagram
```mermaid
graph TD
    Input[Input Handler Module] --> Engine[Game Engine / State Manager]
    Engine --> Renderer[DOM/Canvas Render Module]
    Engine --> Overlay[UI Overlay Manager]
    Engine --> Collision[Collision Detection Module]
    Engine --> Scoring[Scoring & Rule Module]
    Scoring --> State[(State / Memory)]
    Engine --> LocalStore[(LocalStorage)]
```

### 3.2 Architecture Style Justification
A **Client-side Monolith (SPA)** was chosen because the application requires real-time 60 FPS rendering and zero-latency inputs. Network calls for core loop operations would introduce unacceptable latency and violate non-functional requirements.

### 3.3 Service Catalog

*   **Game Engine Service**
    *   *Responsibility:* Orchestrates the `window.requestAnimationFrame` loop.
    *   *Functionality:* Ticks game state, synchronizes rendering, handles game-over triggers.
    *   *Components:* Frontend JavaScript Vanilla engine.
*   **State Manager Component**
    *   *Responsibility:* Maintains the Cartesian coordinates of the snake and food.
    *   *Functionality:* Adds/removes body segments, calculates food spawn coordinates.
    *   *Components:* In-memory data structures.
*   **UI Overlay Manager**
    *   *Responsibility:* Manages stateless HTML overlay views.
    *   *Functionality:* Displays Game Instructions (US-005) on load, reveals Game Over modal and coordinates Restart UI triggers (US-003).
    *   *Components:* HTML/CSS DOM manipulator.
*   **Input Controller**
    *   *Responsibility:* Listens to browser DOM keydown events.
    *   *Functionality:* Maps arrow keys to directional vectors, prevents reverse-direction self-collisions.

## 4. Data Architecture

### 4.1 Logical Data Model Diagram
```mermaid
erDiagram
    GAME_STATE ||--|{ SNAKE_SEGMENT : contains
    GAME_STATE ||--|| FOOD : tracking
    GAME_STATE ||--|| SCORE : maintains
    GAME_STATE ||--|| HIGH_SCORE : persists
    GAME_STATE {
        int status
        int tickRate
    }
    SNAKE_SEGMENT {
        int x_axis
        int y_axis
    }
    FOOD {
        int x_axis
        int y_axis
    }
```

### 4.2 Data Ownership
All runtime data entities (`GameState`, `Snake`, `Food`, `Score`) are owned transiently by the `State Manager Component` in browser RAM. Persistence rules apply strictly to the `High_Score` entity.

### 4.3 Data Flow Diagram
```mermaid
graph LR
    Key[Keyboard Event] -->|Updates Direction| State[In-Memory State]
    State -->|Tick| Loop[Game Loop Process]
    Loop -->|Calculates Math| Matrix[New Coordinate Matrix]
    Matrix -->|Paints Grid| View[User Interface]
    Loop -->|Game Over| Overlay[UI Overlay / LocalStorage]
```

### 4.4 Data Storage Strategy
Data storage is split into two distinct tiers:
1. **Volatile RAM:** For high-performance game state, collision mathematics, and rendering at $60$ FPS. 
2. **Persistent `LocalStorage`:** High scores are written to the browser's persistent `LocalStorage` on game-over and read on initialization to maintain cross-session continuity.

**Food Spawning Logic:** To guarantee overlap prevention and strict $O(N)$ performance, the grid cells available for spawning are dynamically calculated by filtering the total grid against the snake's current segment coordinates. A random index is then chosen from the subset array of guaranteed empty cells, bypassing infinite loops common in randomized hit-and-miss coordinate generators.

## 5. Integration Architecture

### 5.1 Integration Requirements
Although purely client-side, internal modules expose standard Javascript API contracts to decouple systems. 

### 5.2 Interaction Diagram
```mermaid
sequenceDiagram
    participant Player
    participant InputController
    participant GameEngine
    participant OverlayMgr
    participant Storage

    Player->>InputController: Press Key
    InputController->>GameEngine: setDirection()
    loop Game Tick
        GameEngine->>GameEngine: stepGameLogic()
    end
    GameEngine->>GameEngine: Detect Collision (Game Over)
    GameEngine->>Storage: saveHighScore()
    Storage-->>GameEngine: confirmed
    GameEngine->>OverlayMgr: showGameOver()
    OverlayMgr-->>Player: Display Restart Options
```

### 5.3 Communication Patterns
*   **Synchronous Function Calls:** Used for immediate state modification and DOM updates.
*   **Asynchronous Callbacks:** Used for the `requestAnimationFrame` render loop.

### 5.4 API Specification Table
| Method | Path | Service | Description | Auth |
|---|---|---|---|---|
| GET | `/api/v1/scores` | LeaderboardApp | Fetch global high scores (Phase 2) | None |
| POST | `/api/v1/scores` | LeaderboardApp | Submit new game score (Phase 2) | JWT |
| FUNC | `Engine.start()` | GameEngine | Initialize game structures | N/A |
| FUNC | `Engine.stop()` | GameEngine | Halt requestAnimationFrame | N/A |
| FUNC | `State.spawnFood()` | StateManager | Generate non-overlapping food | N/A |
| FUNC | `Render.clear()` | Renderer | Wipes Canvas map clean | N/A |
| FUNC | `Overlay.showInst()` | UI Overlay | Show instructions modal | N/A |
| FUNC | `Overlay.showOver()` | UI Overlay | Show Game Over & Restart buttons | N/A |
| FUNC | `Input.bind()` | Controller | Attaches key listeners | N/A |
| FUNC | `App.syncScore()` | LocalStore | Sync high score to LocalStorage | N/A |

## 6. Security Architecture

### 6.1 Authentication & Authorization strategy
The core game is publicly accessible without login.

### 6.2 Data protection
In-memory data relies on browser sandboxing. No personally identifiable information (PII) is processed or requested.

### 6.3 Network security
Traffic is secured via HTTPS/TLS 1.3 via the CDN provider. Strict Content Security Policy (CSP) headers will be enforced to prevent Cross-Site Scripting (XSS).

## 7. Technology Stack

### 7.1 Technology Decisions Table

| Layer | Technology | Version | Justification |
|---|---|---|---|
| **Frontend UI** | HTML5 / CSS3 | 5/3 | Universal browser compatibility. |
| **Logic** | Vanilla Javascript | ES6+ | High performance, zero dependency bundle size restriction. |
| **Database** | localStorage | Browser | Volatile application; browser key-value persistence ideal for scores. |
| **Hosting** | Vercel | Lts | Provides free-tier, ultra-fast global CDN for static assets. |
| **CI/CD** | GitHub Actions | V2 | Seamless integration with Vercel edge endpoints. |

## 8. Deployment Architecture

### 8.1 Deployment Diagram
```mermaid
graph TD
    Git[GitHub Repo] -->|Push Trigger| Action[GitHub Actions CI/CD]
    Action -->|Build/Lint| Builder[Build Artifact]
    Builder -->|Deploy| Vercel[Vercel CDN Edge Network]
    Vercel -->|Serves HTTPS| BrowserNodes[Global Client Browsers]
```

### 8.2 Environment Strategy
*   **Development:** Localhost node web-server / LiveServer.
*   **Production:** `main` branch deployments triggered automatically via Vercel.

### 8.3 Scalability & High Availability approach
Because compute is offloaded 100% to the end-user's device, backend scalability is mathematically infinite. Availability strictly relies on standard Vercel 99.99% CDN uptime. 

### 8.4 CI/CD Pipeline overview
Code pushes onto `main` trigger a lightweight GitHub Action that runs code formatting checks. Upon success, the artifact is served statically.

## 9. Non-Functional Requirements Mapping

### 9.1 Performance targets
*   Must hit consistent $60$ FPS rendering time. Time per frame calculated as $$FPS = \frac{1000}{60} \approx 16.6ms$$. Logic processing must complete well under 16ms.

### 9.2 Availability & Disaster Recovery
*   SLA target: 99.9%. RPO (Recovery Point Objective): N/A (stateless application logic).

### 9.3 Observability
*   Simple `console.error` local boundaries. 

## 10. Architecture Decision Records (ADRs)

**ADR-001: Usage of Vanilla ES6 over React/Frameworks**
*   **Context:** The application is a grid-based game requiring highly optimized reflow logic.
*   **Alternative Considered:** React.js, Vue.js.
*   **Decision:** Use pure vanilla JavaScript.
*   **Consequences:** Smaller payload size, faster bootstrap time, eliminates overhead which causes jitter in game loops. 

**ADR-002: In-Memory Game State**
*   **Context:** Tracking snake position data during runtime.
*   **Alternative Considered:** Web Workers or IndexDB polling.
*   **Decision:** Direct local array/variable references.
*   **Consequences:** Keeps architecture minimal.

**ADR-003: Food Spawning via Available Cell Subtractive Logic**
*   **Context:** Randomly placing food while preventing overlap with the snake body, fulfilling requirements without massive CPU spikes.
*   **Alternative Considered:** Blind randomized $X/Y$ generation followed by validation loop (re-rolling if overlap occurs).
*   **Decision:** Extract all coordinates into a 1D array, subtract snake occupied indices, and pick a random cell from the remainder.
*   **Consequences:** Achieves predictable $O(N)$ execution time, eliminating worst-case infinite loops when the snake occupies the majority of the map layout.