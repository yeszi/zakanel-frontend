<template>
  <div class="min-h-screen bg-gray-50 flex">
    <!-- Sidebar -->
    <div class="app-sidebar w-64 bg-white border-r border-gray-200 p-4 min-h-screen flex flex-col">
      <h1 class="text-lg font-bold text-blue-700">MENU</h1>
      <p class="text-xs text-gray-400 mt-1">Penerbit</p>
      <nav class="mt-8 space-y-2 flex-1">
        <router-link to="/publisher" class="block px-3 py-2 rounded-lg text-gray-600 hover:bg-gray-50">Dashboard</router-link>
        <router-link to="/publisher/terbitkan" class="block px-3 py-2 rounded-lg text-gray-600 hover:bg-gray-50">(+) Terbitkan Sertifikat</router-link>
        <router-link to="/publisher/draft" class="block px-3 py-2 rounded-lg bg-blue-50 text-blue-700 font-medium">(…) Draft Sertifikat</router-link>
        <router-link to="/publisher/monitoring" class="block px-3 py-2 rounded-lg text-gray-600 hover:bg-gray-50">(=) Monitoring Data</router-link>
      </nav>
      <button @click="logout" class="block w-full text-left px-3 py-2 rounded-lg text-red-600 hover:bg-red-50">Logout</button>
    </div>

    <!-- Content -->
    <div class="app-main flex-1 min-w-0 p-8">
      <div class="flex items-center justify-between mb-6 flex-wrap gap-2">
        <div>
          <h1 class="text-2xl font-bold text-gray-800">Draft Sertifikat</h1>
          <p class="text-sm text-gray-500 mt-1">
            Batch yang sudah di-<em>hash</em> dan memiliki Merkle Root, tetapi belum dicatat di blockchain.
          </p>
        </div>
        <span class="px-3 py-1 rounded-full text-sm font-semibold"
              :class="batches.length >= maxDraft ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'">
          {{ batches.length }} / {{ maxDraft }} draft
        </span>
      </div>

      <!-- Status MetaMask -->
      <div class="mb-6 p-4 rounded-lg border" :class="isConnected ? 'bg-green-50 border-green-200' : 'bg-yellow-50 border-yellow-200'">
        <div class="flex items-center justify-between flex-wrap gap-2">
          <div class="min-w-0">
            <p class="text-sm font-medium" :class="isConnected ? 'text-green-700' : 'text-yellow-700'">
              {{ isConnected ? '✅ Wallet Terhubung' : '⚠️ Wallet Belum Terhubung (dibutuhkan untuk menerbitkan)' }}
            </p>
            <p v-if="isConnected" class="text-xs text-gray-500 mt-1 break-all">{{ walletAddress }}</p>
          </div>
          <button v-if="!isConnected" @click="connectWallet" class="px-4 py-2 bg-orange-500 text-white rounded-lg hover:bg-orange-600 text-sm font-medium">Connect MetaMask</button>
        </div>
      </div>

      <div v-if="loading" class="card text-center text-gray-500 py-10">⏳ Memuat draft...</div>

      <div v-else-if="batches.length === 0" class="card text-center py-10">
        <p class="text-gray-600">Belum ada draft.</p>
        <p class="text-sm text-gray-400 mt-1">Simpan antrean sebagai draft dari halaman Terbitkan Sertifikat.</p>
        <router-link to="/publisher/terbitkan" class="inline-block mt-4 btn-primary px-4 py-2">(+) Terbitkan Sertifikat</router-link>
      </div>

      <div v-else class="space-y-4">
        <div v-for="(b, i) in batches" :key="b.batch_id" class="card">
          <div class="flex items-start justify-between flex-wrap gap-3">
            <div class="min-w-0">
              <p class="text-xs font-semibold text-gray-400 uppercase">Draft {{ i + 1 }}</p>
              <p class="font-semibold text-gray-800">Batch {{ b.batch_id }}</p>
              <p class="text-sm text-gray-500">{{ b.jumlah }} sertifikat · dibuat {{ formatDate(b.created_at) }}</p>
              <p class="text-xs text-gray-500 mt-1 font-mono break-all">Merkle Root: {{ b.merkle_root }}</p>
            </div>
            <span v-if="b.sudah_onchain" class="px-2 py-1 rounded text-xs font-semibold bg-yellow-100 text-yellow-800">
              Sudah di blockchain, belum dikonfirmasi
            </span>
            <span v-else class="px-2 py-1 rounded text-xs font-semibold bg-gray-100 text-gray-700">Belum di blockchain</span>
          </div>

          <!-- daftar peserta -->
          <button class="text-sm text-blue-600 mt-3" @click="toggle(b.batch_id)">
            {{ terbuka[b.batch_id] ? '▲ Sembunyikan peserta' : '▼ Lihat peserta' }}
          </button>
          <div v-if="terbuka[b.batch_id]" class="mt-2 overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="text-left text-gray-500 border-b">
                  <th class="py-2 pr-3">#</th><th class="py-2 pr-3">Nama Peserta</th>
                  <th class="py-2 pr-3">Kegiatan</th><th class="py-2 pr-3">Lokasi</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(c, k) in b.sertifikat" :key="c.public_id" class="border-b last:border-0">
                  <td class="py-2 pr-3 text-gray-400">{{ k + 1 }}</td>
                  <td class="py-2 pr-3">{{ c.nama_peserta }}</td>
                  <td class="py-2 pr-3">{{ c.nama_kegiatan }}</td>
                  <td class="py-2 pr-3">{{ c.nama_lokasi }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- aksi -->
          <div v-if="!b.sudah_onchain" class="flex flex-wrap gap-2 mt-4">
            <button @click="terbitkan(b)" :disabled="!!proses || !isConnected" class="btn-success px-4 py-2 disabled:opacity-50">
              {{ proses === b.batch_id ? '⏳ Menunggu MetaMask...' : '📤 Terbitkan ke Blockchain' }}
            </button>
            <button @click="hapus(b)" :disabled="!!proses" class="btn-danger px-4 py-2 disabled:opacity-50">🗑 Hapus Draft</button>
          </div>
          <div v-else class="mt-4">
            <p class="text-sm text-gray-600 mb-2">
              Transaksi <code>simpanRoot</code> untuk batch ini sudah tercatat, tetapi server belum menerima konfirmasinya.
              Tempel TX hash transaksi tersebut (lihat riwayat aktivitas MetaMask atau Etherscan).
            </p>
            <div class="flex flex-wrap gap-2">
              <input v-model="txInput[b.batch_id]" placeholder="0x..." class="form-input flex-1 min-w-0 font-mono text-sm" />
              <button @click="konfirmasi(b, txInput[b.batch_id])" :disabled="!!proses" class="btn-primary px-4 py-2 disabled:opacity-50">
                {{ proses === b.batch_id ? '⏳ Memeriksa...' : 'Konfirmasi' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../store/auth'
import { useContract } from '../composables/useContract'
import api from '../services/api'

const router = useRouter()
const authStore = useAuthStore()
const contract = useContract()
const isConnected = contract.isConnected
const walletAddress = contract.walletAddress
const connectWallet = async () => await contract.connectWallet()

const batches = ref([])
const maxDraft = ref(3)
const loading = ref(true)
const proses = ref(null)          // batch_id yang sedang diproses
const terbuka = reactive({})
const txInput = reactive({})

const TX_KEY = (id) => `draft_tx_${id}`   // TX hash disimpan lokal untuk jaga-jaga konfirmasi gagal

const formatDate = (d) => d ? new Date(d).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }) : '-'
const toggle = (id) => { terbuka[id] = !terbuka[id] }

const load = async () => {
  loading.value = true
  try {
    const res = await api.get('/sertifikat/draft-batch')
    batches.value = res.data.batches || []
    maxDraft.value = res.data.max_draft || 3
    for (const b of batches.value) {
      const simpan = localStorage.getItem(TX_KEY(b.batch_id))
      if (simpan && !txInput[b.batch_id]) txInput[b.batch_id] = simpan
    }
  } catch (e) {
    alert('❌ Gagal memuat draft: ' + (e.response?.data?.error || e.message))
  }
  loading.value = false
}

const cekWallet = () => {
  const registered = (authStore.user?.wallet_address || '').toLowerCase()
  if (registered && walletAddress.value.toLowerCase() !== registered) {
    throw new Error(`Wallet MetaMask aktif (${walletAddress.value}) berbeda dengan wallet terdaftar (${authStore.user.wallet_address}). Ganti akun di MetaMask.`)
  }
}

const konfirmasi = async (b, txHash) => {
  if (!txHash || !txHash.startsWith('0x')) { alert('⚠️ Masukkan TX hash yang valid (diawali 0x).'); return false }
  proses.value = b.batch_id
  try {
    const res = await api.post('/sertifikat/konfirmasi', {
      merkle_root: b.merkle_root, tx_hash: txHash.trim(), batch_id_onchain: b.batch_id
    })
    if (!res.data.success) throw new Error(res.data.error)
    localStorage.removeItem(TX_KEY(b.batch_id))
    alert(`✅ ${res.data.message}\n🔗 TX: ${txHash.slice(0, 10)}...\n\n📌 QR Code bisa dilihat di Monitoring Data.`)
    await load()
    return true
  } catch (e) {
    alert('❌ Konfirmasi gagal: ' + (e.response?.data?.error || e.message))
    await load()
    return false
  } finally {
    proses.value = null
  }
}

const terbitkan = async (b) => {
  if (!b.first_public_id) { alert('❌ Draft tidak memiliki sertifikat.'); return }
  if (!confirm(`📤 Terbitkan draft batch ${b.batch_id} (${b.jumlah} sertifikat)?\n\n⚠️ Transaksi ini membutuhkan GAS FEE di MetaMask.`)) return
  proses.value = b.batch_id
  try {
    cekWallet()
    const ok = await contract.simpanRoot(b.batch_id, b.merkle_root, b.first_public_id)
    if (!ok) throw new Error(contract.error.value || 'Transaksi gagal')
    localStorage.setItem(TX_KEY(b.batch_id), contract.txHash.value)
  } catch (e) {
    let msg = e.message || 'Terjadi kesalahan'
    if (e.code === 4001 || msg.includes('User denied')) msg = 'Transaksi dibatalkan di MetaMask. Draft tetap tersimpan.'
    else if (msg.includes('insufficient funds')) msg = 'Saldo ETH tidak cukup untuk gas fee!'
    alert('❌ ' + msg)
    proses.value = null
    return
  }
  proses.value = null
  await konfirmasi(b, contract.txHash.value)
}

const hapus = async (b) => {
  if (!confirm(`🗑 Hapus draft batch ${b.batch_id} beserta ${b.jumlah} sertifikatnya?\n\nTindakan ini tidak bisa dibatalkan.`)) return
  proses.value = b.batch_id
  try {
    const res = await api.delete(`/sertifikat/draft-batch/${b.batch_id}`)
    alert('✅ ' + res.data.message)
  } catch (e) {
    alert('❌ ' + (e.response?.data?.error || e.message))
  }
  proses.value = null
  await load()
}

const logout = () => {
  authStore.logout()
  router.push('/')
}

onMounted(load)
</script>
