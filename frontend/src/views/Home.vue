<template>
  <div class="landing" :class="{ 'intro-active': introPhase === 'show', 'intro-lock': introPhase !== 'done' }">
    <!-- ================= INTRO SPLASH ================= -->
    <div v-if="introPhase !== 'done'" class="lp-intro" :class="introPhase">
      <div class="lp-intro-inner">
        <img ref="introLogo" :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="lp-intro-logo" :style="introLogoStyle" />
        <div class="lp-intro-tag">Banking made simple</div>
        <div class="lp-intro-bar"><span></span></div>
      </div>
    </div>
    <!-- ================= NAVBAR ================= -->
    <nav class="lp-nav" :class="{ scrolled: scrolled }">
      <div class="container d-flex align-items-center justify-content-between">
        <a href="#top" class="d-flex align-items-center" @click.prevent="scrollTo('top')">
          <img ref="navLogo" :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="lp-logo" :style="{ opacity: introPhase === 'done' ? 1 : 0 }" />
        </a>

        <ul class="lp-links d-none d-lg-flex">
          <li v-for="l in links" :key="l.id">
            <a :href="'#' + l.id" @click.prevent="scrollTo(l.id)">{{ l.label }}</a>
          </li>
        </ul>

        <div class="d-none d-lg-flex align-items-center gap-2">
          <router-link to="/staff/login" class="lp-staff-link">Staff Login</router-link>
          <router-link to="/login" class="btn lp-btn-ghost">Login</router-link>
          <router-link to="/register" class="btn btn-gold px-4">Open Account</router-link>
        </div>

        <button class="lp-burger d-lg-none" @click="menuOpen = !menuOpen" aria-label="Menu">
          <span></span><span></span><span></span>
        </button>
      </div>

      <!-- Mobile menu -->
      <div v-if="menuOpen" class="lp-mobile d-lg-none">
        <a v-for="l in links" :key="l.id" :href="'#' + l.id" @click.prevent="scrollTo(l.id)">{{ l.label }}</a>
        <router-link to="/login" class="btn lp-btn-ghost w-100 mt-2">Customer Login</router-link>
        <router-link to="/staff/login" class="btn lp-btn-ghost w-100 mt-2">Staff Login</router-link>
        <router-link to="/register" class="btn btn-gold w-100 mt-2">Open Account</router-link>
      </div>
    </nav>

    <!-- ================= HERO ================= -->
    <header id="top" class="lp-hero">
      <div class="lp-glow lp-glow-1"></div>
      <div class="lp-glow lp-glow-2"></div>
      <div class="container position-relative">
        <div class="row align-items-center g-5">
          <div class="col-lg-6">
            <span class="lp-pill"><span class="dot"></span> AI-powered digital banking</span>
            <h1 class="lp-h1">
              Banking made <span class="gb-gold-text">simple</span>,<br />
              secure and smart.
            </h1>
            <p class="lp-lead">
              Send money, pay bills, track every rupee and get personal spending advice from
              your own AI coach, all from one beautiful dashboard.
            </p>
            <div class="d-flex flex-wrap gap-3 mt-4">
              <router-link to="/register" class="btn btn-gold btn-lg px-4 py-3">
                Open a free account <span class="ms-1">→</span>
              </router-link>
              <router-link to="/login" class="btn lp-btn-ghost btn-lg px-4 py-3">
                Login to Net Banking
              </router-link>
            </div>
            <div class="lp-trust">
              <div><strong>₹10,000</strong><span>welcome balance</span></div>
              <div><strong>OTP</strong><span>secured logins</span></div>
              <div><strong>24×7</strong><span>AI assistant</span></div>
            </div>
          </div>

          <div class="col-lg-6">
            <div class="lp-hero-visual">
              <img :src="require('@/assets/brand/banner-hero.jpg')" alt="GIRO Bank, banking made simple" class="lp-hero-img" />
              <div class="lp-float lp-float-1">
                <div class="lp-float-icon">↗</div>
                <div>
                  <small>Transfer sent</small>
                  <strong>₹ 2,500.00</strong>
                </div>
              </div>
              <div class="lp-float lp-float-2">
                <div class="lp-float-icon ok">✓</div>
                <div>
                  <small>KYC status</small>
                  <strong>Verified</strong>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </header>

    <!-- ================= STATS STRIP ================= -->
    <section class="lp-stats">
      <div class="container">
        <div class="row g-4 text-center">
          <div class="col-6 col-md-3" v-for="s in stats" :key="s.label">
            <div class="lp-stat-num">{{ s.value }}</div>
            <div class="lp-stat-label">{{ s.label }}</div>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= FEATURES ================= -->
    <section id="features" class="lp-section">
      <div class="container">
        <div class="lp-head">
          <span class="lp-eyebrow">Features</span>
          <h2>Everything your money needs, in one place</h2>
          <p>Built for everyday banking, with security at every step.</p>
        </div>
        <div class="row g-4">
          <div class="col-md-6 col-lg-4" v-for="f in features" :key="f.title">
            <div class="lp-card h-100">
              <div class="lp-card-icon" v-html="f.icon"></div>
              <h5>{{ f.title }}</h5>
              <p>{{ f.text }}</p>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= HOW IT WORKS ================= -->
    <section id="how" class="lp-section lp-alt">
      <div class="container">
        <div class="lp-head">
          <span class="lp-eyebrow">Get started</span>
          <h2>Open your account in 4 easy steps</h2>
          <p>Fully digital. No branch visit, no paperwork.</p>
        </div>
        <div class="row g-4">
          <div class="col-md-6 col-lg-3" v-for="(st, i) in steps" :key="st.title">
            <div class="lp-step h-100">
              <div class="lp-step-num">0{{ i + 1 }}</div>
              <h6>{{ st.title }}</h6>
              <p>{{ st.text }}</p>
            </div>
          </div>
        </div>
        <div class="text-center mt-5">
          <router-link to="/register" class="btn btn-gold btn-lg px-5 py-3">Start now, it's free</router-link>
        </div>
      </div>
    </section>

    <!-- ================= ABOUT ================= -->
    <section id="about" class="lp-section">
      <div class="container">
        <div class="row align-items-center g-5">
          <div class="col-lg-6">
            <img :src="require('@/assets/brand/banner-solutions.jpg')" alt="Personalized financial solutions" class="lp-about-img" />
          </div>
          <div class="col-lg-6">
            <span class="lp-eyebrow">About GIRO Bank</span>
            <h2 class="lp-h2">Personalized financial solutions for a better tomorrow</h2>
            <p class="lp-p">
              GIRO Bank brings customers, bank employees and managers onto one modern platform.
              Customers bank on the go, employees verify KYC and resolve issues with AI help,
              and managers keep the whole team on track.
            </p>
            <ul class="lp-check">
              <li>Bank-grade password hashing and OTP verification</li>
              <li>AI document checks for faster KYC approval</li>
              <li>Smart dispute handling with suggested replies</li>
              <li>Clear spending insights with live charts</li>
            </ul>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= PORTALS ================= -->
    <section id="portals" class="lp-section lp-alt">
      <div class="container">
        <div class="lp-head">
          <span class="lp-eyebrow">Portals</span>
          <h2>One bank, three experiences</h2>
          <p>Pick your portal and sign in.</p>
        </div>
        <div class="row g-4">
          <div class="col-md-4" v-for="p in portals" :key="p.title">
            <div class="lp-portal h-100" :class="{ featured: p.featured }">
              <div class="lp-portal-tag">{{ p.tag }}</div>
              <h4>{{ p.title }}</h4>
              <p>{{ p.text }}</p>
              <ul>
                <li v-for="it in p.items" :key="it">{{ it }}</li>
              </ul>
              <div class="d-grid gap-2 mt-auto">
                <router-link :to="p.link" class="btn" :class="p.featured ? 'btn-gold' : 'btn-primary'">
                  {{ p.cta }}
                </router-link>
                <router-link v-if="p.featured" to="/register" class="btn lp-btn-ghost-dark">New customer? Register</router-link>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= CTA BAND ================= -->
    <section class="lp-cta">
      <div class="container">
        <div class="lp-cta-box">
          <div>
            <h2>Ready to bank smarter?</h2>
            <p>Open your GIRO Bank account in minutes and get ₹10,000 to start.</p>
          </div>
          <div class="d-flex flex-wrap gap-3">
            <router-link to="/register" class="btn btn-gold btn-lg px-4">Open Account</router-link>
            <router-link to="/login" class="btn lp-btn-ghost btn-lg px-4">Login</router-link>
          </div>
        </div>
      </div>
    </section>

    <!-- ================= FOOTER ================= -->
    <footer id="contact" class="lp-footer">
      <div class="container">
        <div class="row g-4">
          <div class="col-lg-4">
            <img :src="require('@/assets/brand/logo-dark.png')" alt="GIRO Bank" class="lp-logo mb-3" />
            <p class="lp-foot-text">Banking made simple. Secure, AI-powered digital banking for everyone.</p>
          </div>
          <div class="col-6 col-lg-2">
            <h6>Explore</h6>
            <a v-for="l in links" :key="l.id" :href="'#' + l.id" @click.prevent="scrollTo(l.id)">{{ l.label }}</a>
          </div>
          <div class="col-6 col-lg-2">
            <h6>Account</h6>
            <router-link to="/login">Login</router-link>
            <router-link to="/register">Open Account</router-link>
            <router-link to="/forgot">Forgot Password</router-link>
          </div>
          <div class="col-6 col-lg-2">
            <h6>Staff</h6>
            <router-link to="/staff/login">Employee Login</router-link>
            <router-link to="/staff/login">Manager Login</router-link>
            <router-link to="/staff/register">Staff Onboarding</router-link>
          </div>
          <div class="col-6 col-lg-2">
            <h6>Contact</h6>
            <span>gauravkr.pro@gmail.com</span>
            <span>1800-123-4567</span>
          </div>
        </div>
        <div class="lp-foot-bottom">
          <span>© 2025 GIRO Bank. All rights reserved.</span>
          <div class="lp-credit">
            <span>Made by Software Engineering Team</span>
            <span>Team Lead: <strong class="lp-tl">Gaurav Kumar</strong></span>
          </div>
        </div>
      </div>
    </footer>
  </div>
</template>

<script>
const icon = (path) =>
  `<svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">${path}</svg>`;

export default {
  name: "HomePage",
  data() {
    return {
      scrolled: false,
      introPhase: "show",
      introLogoStyle: {},
      menuOpen: false,
      links: [
        { id: "features", label: "Features" },
        { id: "how", label: "How it works" },
        { id: "about", label: "About" },
        { id: "portals", label: "Portals" },
        { id: "contact", label: "Contact" },
      ],
      stats: [
        { value: "3", label: "Portals in one app" },
        { value: "4", label: "Step digital KYC" },
        { value: "₹0", label: "Account opening fee" },
        { value: "100%", label: "OTP protected" },
      ],
      features: [
        { title: "Instant Fund Transfers", text: "Send money to saved beneficiaries with OTP and transaction-password checks.", icon: icon('<path d="M22 2 11 13"/><path d="M22 2 15 22l-4-9-9-4 20-7z"/>') },
        { title: "Bill Payments & Recharge", text: "Pay electricity, mobile, DTH and FASTag bills in a couple of taps.", icon: icon('<rect x="2" y="5" width="20" height="14" rx="2"/><path d="M2 10h20"/>') },
        { title: "AI Spending Coach", text: "Ask questions about your spending and get personal, practical advice.", icon: icon('<path d="M12 3v3M12 18v3M3 12h3M18 12h3"/><circle cx="12" cy="12" r="4"/>') },
        { title: "Digital KYC", text: "Upload Aadhaar, PAN, photo and signature. AI checks them for faster approval.", icon: icon('<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>') },
        { title: "Live Spending Analytics", text: "See where your money goes with category charts and full history.", icon: icon('<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 5-6"/>') },
        { title: "Disputes & Support", text: "Raise a dispute, track its status, and get quick resolutions.", icon: icon('<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/>') },
      ],
      steps: [
        { title: "Register", text: "Sign up with your name, email, phone and passwords." },
        { title: "Upload KYC", text: "Add Aadhaar, PAN, photo and signature securely." },
        { title: "Verify OTP", text: "Confirm your KYC with a one-time password." },
        { title: "Start banking", text: "Once approved, get your account number and ₹10,000." },
      ],
      portals: [
        { tag: "For you", title: "Customer", text: "Your personal banking space.", items: ["Balance & transactions", "Transfers & bills", "AI assistant", "Profile & disputes"], cta: "Customer Login", link: "/login", featured: true },
        { tag: "For staff", title: "Employee", text: "Verify and support customers.", items: ["Pending KYC review", "AI KYC analysis", "Customer issues", "Task list"], cta: "Employee Login", link: "/staff/login" },
        { tag: "For leadership", title: "Manager", text: "Run the branch with clarity.", items: ["KYC final approval", "Create & assign tasks", "Track active tasks", "Team analytics"], cta: "Manager Login", link: "/staff/login" },
      ],
    };
  },
  mounted() {
    window.addEventListener("scroll", this.onScroll, { passive: true });
    this.onScroll();
    this.playIntro();
  },
  beforeUnmount() {
    window.removeEventListener("scroll", this.onScroll);
  },
  methods: {
    playIntro() {
      const reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      if (reduce) { this.introPhase = "done"; return; }
      window.scrollTo(0, 0);
      // 1) Big "GIRO Bank" shows in the centre
      setTimeout(() => {
        // 2) Logo flies to its place in the navbar while the page appears
        const from = this.$refs.introLogo && this.$refs.introLogo.getBoundingClientRect();
        const to = this.$refs.navLogo && this.$refs.navLogo.getBoundingClientRect();
        if (from && to && from.width) {
          const scale = to.width / from.width;
          const dx = to.left + to.width / 2 - (from.left + from.width / 2);
          const dy = to.top + to.height / 2 - (from.top + from.height / 2);
          this.introLogoStyle = { transform: `translate(${dx}px, ${dy}px) scale(${scale})` };
        }
        this.introPhase = "leaving";
        // 3) Done: hand over to the real navbar logo
        setTimeout(() => { this.introPhase = "done"; }, 1000);
      }, 1500);
    },
    onScroll() {
      this.scrolled = window.scrollY > 20;
    },
    scrollTo(id) {
      this.menuOpen = false;
      const el = document.getElementById(id);
      if (el) {
        const y = el.getBoundingClientRect().top + window.scrollY - 70;
        window.scrollTo({ top: y, behavior: "smooth" });
      }
    },
  },
};
</script>

<style scoped>
.landing {
  --navy: #050b18;
  --navy-2: #0b1f3a;
  --blue: #1ea7ff;
  --cyan: #4fe3ff;
  background: #f6f8fc;
  color: #0f172a;
  overflow-x: hidden;
}

/* ---------- Intro splash ---------- */
.lp-intro {
  position: fixed; inset: 0; z-index: 2000;
  display: grid; place-items: center;
}
.lp-intro::before {
  content: ""; position: absolute; inset: 0;
  background: radial-gradient(700px 400px at 50% 40%, rgba(30, 167, 255, .22), transparent 70%), #050b18;
  transition: opacity .7s ease .15s;
}
.lp-intro.leaving { pointer-events: none; }
.lp-intro.leaving::before { opacity: 0; }
.lp-intro.leaving .lp-intro-logo { animation: none; }
.lp-intro-inner { position: relative; display: flex; flex-direction: column; align-items: center; }
.lp-intro-logo {
  width: min(520px, 78vw); height: auto;
  transform-origin: center center;
  animation: introIn .9s cubic-bezier(.2, .8, .2, 1) both;
  transition: transform .9s cubic-bezier(.65, 0, .35, 1);
  filter: drop-shadow(0 10px 40px rgba(30, 167, 255, .45));
}
.lp-intro-tag {
  margin-top: 18px; color: rgba(255, 255, 255, .7);
  letter-spacing: .42em; text-transform: uppercase; font-size: .8rem; font-weight: 600;
  animation: introFade .8s .45s ease both;
}
.lp-intro-bar { margin-top: 26px; width: 160px; height: 3px; border-radius: 3px; background: rgba(255, 255, 255, .1); overflow: hidden; animation: introFade .5s .5s ease both; }
.lp-intro-bar span { display: block; height: 100%; width: 100%; background: linear-gradient(90deg, #0a5cff, #4fe3ff); transform-origin: left; animation: introLoad 1s .5s ease both; }
.lp-intro.leaving .lp-intro-tag, .lp-intro.leaving .lp-intro-bar { opacity: 0; transition: opacity .25s ease; animation: none; }
@keyframes introIn { from { opacity: 0; transform: scale(.85); filter: blur(8px); } to { opacity: 1; transform: scale(1); } }
@keyframes introFade { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes introLoad { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* Page content rises in while the logo flies to the navbar */
.landing.intro-lock { height: 100vh; overflow: hidden; }
.landing .lp-hero .container,
.landing .lp-links, .landing .lp-nav .btn { transition: opacity .8s ease .15s, transform .8s ease .15s; }
.landing.intro-active .lp-hero .container,
.landing.intro-active .lp-links,
.landing.intro-active .lp-nav .btn { opacity: 0; transform: translateY(24px); }

/* ---------- Navbar ---------- */
.lp-nav {
  position: fixed;
  top: 0; left: 0; right: 0;
  z-index: 1050;
  padding: 18px 0;
  transition: background .25s ease, padding .25s ease, box-shadow .25s ease;
}
.lp-nav.scrolled {
  background: rgba(5, 11, 24, 0.85);
  backdrop-filter: blur(14px);
  -webkit-backdrop-filter: blur(14px);
  padding: 10px 0;
  box-shadow: 0 8px 30px rgba(0, 0, 0, .25);
}
.lp-logo { height: 40px; width: auto; }
.lp-links { list-style: none; gap: 32px; margin: 0; padding: 0; }
.lp-links a { color: rgba(255, 255, 255, .75); text-decoration: none; font-weight: 500; font-size: .95rem; transition: color .15s; }
.lp-links a:hover { color: #fff; }
.lp-staff-link { color: rgba(255, 255, 255, .7); text-decoration: none; font-weight: 600; font-size: .9rem; margin-right: 8px; }
.lp-staff-link:hover { color: #4fe3ff; }
.lp-btn-ghost {
  color: #fff !important;
  border: 1px solid rgba(255, 255, 255, .25) !important;
  background: rgba(255, 255, 255, .04) !important;
}
.lp-btn-ghost:hover { background: rgba(255, 255, 255, .12) !important; border-color: rgba(255, 255, 255, .45) !important; }
.lp-btn-ghost-dark { color: var(--navy-2) !important; border: 1px solid #d6dbe6 !important; background: transparent !important; }
.lp-btn-ghost-dark:hover { border-color: var(--blue) !important; color: var(--blue) !important; }
.lp-burger { background: none; border: 0; display: flex; flex-direction: column; gap: 5px; padding: 6px; }
.lp-burger span { width: 24px; height: 2px; background: #fff; border-radius: 2px; }
.lp-mobile {
  background: rgba(5, 11, 24, .97);
  padding: 16px 24px 24px;
  display: flex; flex-direction: column;
}
.lp-mobile a:not(.btn) { color: rgba(255, 255, 255, .85); padding: 10px 0; text-decoration: none; border-bottom: 1px solid rgba(255, 255, 255, .06); }

/* ---------- Hero ---------- */
.lp-hero {
  position: relative;
  background: radial-gradient(1000px 500px at 80% 0%, rgba(30, 167, 255, .18), transparent 60%),
              linear-gradient(180deg, #050b18 0%, #071630 100%);
  color: #fff;
  padding: 150px 0 110px;
  overflow: hidden;
}
.lp-glow { position: absolute; border-radius: 50%; filter: blur(90px); opacity: .5; pointer-events: none; }
.lp-glow-1 { width: 420px; height: 420px; background: #0a5cff; top: -120px; left: -120px; opacity: .35; }
.lp-glow-2 { width: 380px; height: 380px; background: #1ea7ff; bottom: -160px; right: 10%; opacity: .3; }
.lp-pill {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 6px 14px; border-radius: 999px;
  background: rgba(30, 167, 255, .12); border: 1px solid rgba(30, 167, 255, .35);
  color: var(--cyan); font-size: .85rem; font-weight: 600;
}
.lp-pill .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--cyan); box-shadow: 0 0 10px var(--cyan); }
.lp-h1 { font-size: clamp(2.4rem, 5vw, 3.9rem); font-weight: 800; line-height: 1.08; letter-spacing: -0.03em; margin: 22px 0 18px; color: #fff; }
.lp-lead { font-size: 1.15rem; color: rgba(255, 255, 255, .72); max-width: 540px; line-height: 1.7; }
.lp-trust { display: flex; gap: 36px; margin-top: 44px; flex-wrap: wrap; }
.lp-trust div { display: flex; flex-direction: column; }
.lp-trust strong { font-size: 1.4rem; color: #fff; }
.lp-trust span { font-size: .85rem; color: rgba(255, 255, 255, .55); }
.lp-hero-visual { position: relative; }
.lp-hero-img {
  width: 100%; border-radius: 24px;
  border: 1px solid rgba(79, 227, 255, .25);
  box-shadow: 0 30px 80px rgba(10, 92, 255, .35), 0 0 0 8px rgba(255, 255, 255, .03);
}
.lp-float {
  position: absolute; display: flex; align-items: center; gap: 12px;
  background: rgba(255, 255, 255, .96); color: #0f172a;
  padding: 12px 18px; border-radius: 16px;
  box-shadow: 0 18px 40px rgba(0, 0, 0, .3);
  animation: float 5s ease-in-out infinite;
}
.lp-float small { display: block; color: #64748b; font-size: .75rem; }
.lp-float strong { font-size: 1rem; }
.lp-float-1 { left: -20px; bottom: -28px; }
.lp-float-2 { right: -14px; top: -26px; animation-delay: 1.5s; }
.lp-float-icon {
  width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center;
  background: linear-gradient(135deg, #0a5cff, #1ea7ff); color: #fff; font-weight: 700;
}
.lp-float-icon.ok { background: linear-gradient(135deg, #10b981, #34d399); }
@keyframes float { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }

/* ---------- Stats ---------- */
.lp-stats { background: #071630; color: #fff; padding: 40px 0; border-top: 1px solid rgba(255, 255, 255, .06); }
.lp-stat-num { font-size: 2rem; font-weight: 800; background: linear-gradient(135deg, #1ea7ff, #4fe3ff); -webkit-background-clip: text; background-clip: text; color: transparent; }
.lp-stat-label { color: rgba(255, 255, 255, .6); font-size: .9rem; }

/* ---------- Sections ---------- */
.lp-section { padding: 100px 0; }
.lp-alt { background: #eef2f9; }
.lp-head { text-align: center; max-width: 640px; margin: 0 auto 56px; }
.lp-head h2, .lp-h2 { font-size: clamp(1.8rem, 3.4vw, 2.6rem); font-weight: 800; letter-spacing: -0.02em; margin: 10px 0 12px; color: #0b1f3a; }
.lp-head p, .lp-p { color: #5b6b82; font-size: 1.05rem; line-height: 1.7; }
.lp-eyebrow { color: #0a84ff; font-weight: 700; text-transform: uppercase; font-size: .78rem; letter-spacing: .14em; }

.lp-card {
  background: #fff; border: 1px solid #e6eaf2; border-radius: 20px; padding: 30px;
  transition: transform .2s ease, box-shadow .2s ease, border-color .2s ease;
}
.lp-card:hover { transform: translateY(-6px); box-shadow: 0 24px 50px rgba(11, 31, 58, .1); border-color: rgba(30, 167, 255, .4); }
.lp-card-icon {
  width: 54px; height: 54px; border-radius: 16px; display: grid; place-items: center; margin-bottom: 20px;
  background: linear-gradient(135deg, rgba(10, 92, 255, .1), rgba(79, 227, 255, .18)); color: #0a5cff;
}
.lp-card h5 { font-weight: 700; color: #0b1f3a; }
.lp-card p { color: #5b6b82; margin: 0; line-height: 1.6; }

.lp-step { background: #fff; border-radius: 20px; padding: 28px; border: 1px solid #e3e8f1; position: relative; }
.lp-step-num { font-size: 2.2rem; font-weight: 800; line-height: 1; margin-bottom: 14px; background: linear-gradient(135deg, #0a5cff, #4fe3ff); -webkit-background-clip: text; background-clip: text; color: transparent; }
.lp-step h6 { font-weight: 700; color: #0b1f3a; font-size: 1.05rem; }
.lp-step p { color: #5b6b82; margin: 0; font-size: .95rem; }

.lp-about-img { width: 100%; border-radius: 24px; box-shadow: 0 30px 60px rgba(11, 31, 58, .2); }
.lp-check { list-style: none; padding: 0; margin: 24px 0 0; }
.lp-check li { padding: 8px 0 8px 34px; position: relative; color: #22324a; font-weight: 500; }
.lp-check li::before {
  content: "✓"; position: absolute; left: 0; top: 7px;
  width: 22px; height: 22px; border-radius: 50%; display: grid; place-items: center;
  background: rgba(30, 167, 255, .14); color: #0a84ff; font-size: .75rem; font-weight: 800;
}

.lp-portal {
  background: #fff; border: 1px solid #e3e8f1; border-radius: 24px; padding: 32px;
  display: flex; flex-direction: column; transition: transform .2s, box-shadow .2s;
}
.lp-portal:hover { transform: translateY(-6px); box-shadow: 0 24px 50px rgba(11, 31, 58, .12); }
.lp-portal.featured { background: linear-gradient(160deg, #0b1f3a, #0a2d5c); color: #fff; border-color: rgba(79, 227, 255, .35); }
.lp-portal.featured h4, .lp-portal.featured li { color: #fff; }
.lp-portal.featured p { color: rgba(255, 255, 255, .7); }
.lp-portal.featured .lp-btn-ghost-dark { color: #fff !important; border-color: rgba(255, 255, 255, .3) !important; }
.lp-portal-tag { font-size: .72rem; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: #0a84ff; }
.lp-portal.featured .lp-portal-tag { color: var(--cyan); }
.lp-portal h4 { font-weight: 800; color: #0b1f3a; margin: 8px 0 6px; }
.lp-portal p { color: #5b6b82; }
.lp-portal ul { list-style: none; padding: 0; margin: 8px 0 24px; }
.lp-portal li { padding: 6px 0; color: #22324a; font-size: .95rem; }
.lp-portal li::before { content: "•"; color: var(--blue); font-weight: 800; margin-right: 10px; }

/* ---------- CTA ---------- */
.lp-cta { padding: 0 0 100px; background: #eef2f9; }
.lp-cta-box {
  display: flex; align-items: center; justify-content: space-between; gap: 24px; flex-wrap: wrap;
  padding: 48px 56px; border-radius: 28px; color: #fff;
  background: radial-gradient(600px 300px at 90% 0%, rgba(79, 227, 255, .35), transparent 60%),
              linear-gradient(135deg, #0a2d5c 0%, #0a5cff 100%);
  box-shadow: 0 30px 70px rgba(10, 92, 255, .3);
}
.lp-cta-box h2 { font-weight: 800; margin: 0 0 6px; color: #fff; }
.lp-cta-box p { margin: 0; color: rgba(255, 255, 255, .8); }
.lp-cta-box .btn-gold { background: #fff !important; color: #0a2d5c !important; }

/* ---------- Footer ---------- */
.lp-footer { background: #050b18; color: rgba(255, 255, 255, .7); padding: 70px 0 30px; }
.lp-footer h6 { color: #fff; font-weight: 700; margin-bottom: 14px; }
.lp-footer a, .lp-footer span { display: block; color: rgba(255, 255, 255, .6); text-decoration: none; padding: 4px 0; font-size: .93rem; }
.lp-footer a:hover { color: var(--cyan); }
.lp-foot-text { max-width: 300px; font-size: .95rem; }
.lp-foot-bottom {
  display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px;
  border-top: 1px solid rgba(255, 255, 255, .08); margin-top: 48px; padding-top: 24px;
}
.lp-foot-bottom span { display: inline; font-size: .85rem; }
.lp-credit { text-align: right; }
.lp-credit span { display: block !important; }
@media (max-width: 575.98px) { .lp-credit { text-align: left; } }
.lp-foot-bottom .lp-tl { color: #4fe3ff; font-weight: 700; }

@media (max-width: 991.98px) {
  .lp-hero { padding: 120px 0 90px; }
  .lp-float-1 { left: 8px; }
  .lp-float-2 { right: 8px; }
  .lp-cta-box { padding: 36px 28px; }
}

/* =====================================================================
   LIGHT THEME (white) overrides. Delete this block to go back to dark.
   ===================================================================== */
.lp-intro::before { background: radial-gradient(700px 400px at 50% 40%, rgba(30, 167, 255, .16), transparent 70%), #eef4fc; }
.lp-intro-logo { filter: drop-shadow(0 10px 30px rgba(10, 92, 255, .18)); }
.lp-intro-tag { color: #5b6b82; }
.lp-intro-bar { background: rgba(11, 31, 58, .08); }

.lp-nav.scrolled { background: rgba(240, 246, 254, .9); box-shadow: 0 1px 0 #e6eaf2, 0 8px 24px rgba(11, 31, 58, .06); }
.lp-links a { color: #334155; }
.lp-links a:hover { color: #0a5cff; }
.lp-staff-link { color: #475569; }
.lp-staff-link:hover { color: #0a5cff; }
.lp-btn-ghost { color: #0b1f3a !important; border: 1px solid #d6dbe6 !important; background: #fff !important; }
.lp-btn-ghost:hover { border-color: #1ea7ff !important; color: #0a5cff !important; background: #f3f9ff !important; }
.lp-burger span { background: #0b1f3a; }
.lp-mobile { background: rgba(240, 246, 254, .98); box-shadow: 0 16px 30px rgba(11, 31, 58, .08); }
.lp-mobile a:not(.btn) { color: #1e293b; border-bottom-color: #eef1f6; }

.lp-hero {
  background:
    radial-gradient(900px 520px at 85% 0%, rgba(30, 167, 255, .16), transparent 60%),
    radial-gradient(700px 420px at 0% 100%, rgba(10, 92, 255, .08), transparent 60%),
    linear-gradient(180deg, #e9f2fe 0%, #eef4fc 100%);
  color: #0b1f3a;
}
.lp-glow-1 { opacity: .12; }
.lp-glow-2 { opacity: .12; }
.lp-pill { color: #0a6fd6; background: rgba(30, 167, 255, .1); }
.lp-pill .dot { background: #1ea7ff; box-shadow: 0 0 8px #1ea7ff; }
.lp-h1 { color: #0b1f3a; }
.lp-lead { color: #475569; }
.lp-trust strong { color: #0b1f3a; }
.lp-trust span { color: #64748b; }
.lp-hero-img { border-color: rgba(30, 167, 255, .25); box-shadow: 0 30px 70px rgba(10, 92, 255, .2), 0 0 0 8px rgba(30, 167, 255, .06); }
.lp-float { box-shadow: 0 16px 40px rgba(11, 31, 58, .12); border: 1px solid #e6eaf2; }

.lp-stats { background: #f4f8fe; color: #0b1f3a; border-top: 1px solid #e6eaf2; border-bottom: 1px solid #e6eaf2; }
.lp-stat-label { color: #64748b; }

.lp-portal.featured { background: linear-gradient(160deg, #f0f7ff, #e3f1ff); color: #0b1f3a; border: 1.5px solid rgba(30, 167, 255, .55); box-shadow: 0 20px 44px rgba(10, 92, 255, .12); }
.lp-portal.featured h4 { color: #0b1f3a; }
.lp-portal.featured li { color: #22324a; }
.lp-portal.featured p { color: #5b6b82; }
.lp-portal.featured .lp-portal-tag { color: #0a84ff; }
.lp-portal.featured .lp-btn-ghost-dark { color: #0b1f3a !important; border-color: #c9d6ea !important; background: #fff !important; }

.lp-footer { background: #e9f1fc; color: #475569; border-top: 1px solid #e6eaf2; }
.lp-footer h6 { color: #0b1f3a; }
.lp-footer a, .lp-footer span { color: #64748b; }
.lp-footer a:hover { color: #0a5cff; }
.lp-foot-bottom { border-top-color: #d8e3f3; }
.landing { background: #eef4fc; }
.lp-alt { background: #e4edfa; }
.lp-cta { background: #e4edfa; }
.lp-foot-bottom .lp-tl { color: #0a5cff; }
</style>
