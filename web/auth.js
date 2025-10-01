// Configure this with your Firebase project credentials
const firebaseConfig = {
  apiKey: "AIzaSyA2t7aFhTDigB-K-oIhSk75W8hTjkKcyMo",
  authDomain: "blind-assist-d5db6.firebaseapp.com",
  projectId: "blind-assist-d5db6",
  appId: "1:120824308513:web:df9ae59132af836f0b1460",
};

// Initialize
let app, auth;
document.addEventListener('DOMContentLoaded', () => {
  if (!firebase.apps.length) {
    app = firebase.initializeApp(firebaseConfig);
  } else {
    app = firebase.app();
  }
  auth = firebase.auth();

  const signinForm = document.getElementById('signinForm');
  if (signinForm) {
    signinForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('email').value;
      const password = document.getElementById('password').value;
      try {
        await auth.signInWithEmailAndPassword(email, password);
        window.location.href = './index.html';
      } catch (err) {
        alert(err.message);
      }
    });
  }

  const signupForm = document.getElementById('signupForm');
  if (signupForm) {
    signupForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const email = document.getElementById('email').value;
      const password = document.getElementById('password').value;
      try {
        await auth.createUserWithEmailAndPassword(email, password);
        window.location.href = './index.html';
      } catch (err) {
        alert(err.message);
      }
    });
  }

  const googleBtn = document.getElementById('googleSignIn');
  if (googleBtn) {
    googleBtn.addEventListener('click', async () => {
      try {
        const provider = new firebase.auth.GoogleAuthProvider();
        await auth.signInWithPopup(provider);
        window.location.href = './index.html';
      } catch (err) {
        alert(err.message);
      }
    });
  }

  const githubBtn = document.getElementById('githubSignIn');
  if (githubBtn) {
    githubBtn.addEventListener('click', async () => {
      try {
        const provider = new firebase.auth.GithubAuthProvider();
        await auth.signInWithPopup(provider);
        window.location.href = './index.html';
      } catch (err) {
        alert(err.message);
      }
    });
  }
});


