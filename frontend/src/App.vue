<template>
  <!-- Bar atas khusus layar kecil (HP). Hanya muncul di halaman yang punya sidebar (Admin/Penerbit). -->
  <header v-if="hasSidebar" class="mobile-topbar md:hidden">
    <button
      type="button"
      class="mobile-burger"
      :aria-expanded="navOpen ? 'true' : 'false'"
      aria-label="Buka menu"
      @click="toggleNav"
    >
      <svg v-if="!navOpen" class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16" />
      </svg>
      <svg v-else class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
      </svg>
    </button>
    <span class="font-semibold text-blue-700 truncate">{{ pageTitle }}</span>
    <span class="w-10"></span>
  </header>

  <!-- Latar gelap saat menu terbuka; ketuk untuk menutup -->
  <div v-if="hasSidebar && navOpen" class="mobile-overlay md:hidden" @click="closeNav"></div>

  <router-view />
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from './store/auth'

const authStore = useAuthStore()
const route = useRoute()

const navOpen = ref(false)

// Halaman Admin/Penerbit = halaman yang butuh login dan punya sidebar
const hasSidebar = computed(() => route.meta?.requiresAuth === true)

const titles = {
  AdminDashboard: 'Dashboard Admin',
  AuditLog: 'Audit Log',
  TambahPenerbit: 'Tambah Penerbit',
  DataPenerbit: 'Data Penerbit',
  PublisherDashboard: 'Dashboard Penerbit',
  TerbitkanSertifikat: 'Terbitkan Sertifikat',
  MonitoringData: 'Monitoring Data',
  DraftSertifikat: 'Draft Sertifikat',
}
const pageTitle = computed(() => titles[route.name] || 'Menu')

const setNav = (open) => {
  navOpen.value = open
  document.documentElement.classList.toggle('nav-open', open)
}
const toggleNav = () => setNav(!navOpen.value)
const closeNav = () => setNav(false)

// Tutup menu otomatis setiap pindah halaman
watch(() => route.fullPath, closeNav)

onMounted(() => {
  authStore.initAuth()
})
</script>
