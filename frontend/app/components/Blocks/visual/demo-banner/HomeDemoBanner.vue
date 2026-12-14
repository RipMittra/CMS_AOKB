<script setup>
import { hospital, navigation } from '~/shared/siteNavigation.js'
import { safeTileUrl } from '~/shared/blocks/infoTiles.js'

const props = defineProps({ settings: { type: Object, default: () => ({}) } })

const booking = navigation.find(item => item.id === 'patients')?.groups
  .flatMap(group => group.links).find(link => link.title === 'Запись через Регистратуру28')
const titleId = useId()
const heading = computed(() => /^h[1-6]$/.test(props.settings.level) ? props.settings.level : 'h1')
const image = computed(() => safeTileUrl(props.settings.image) || '/images/ift1hoq0w3k2vo5cp2ftsdkmb4ctybt3.png')
const links = computed(() => [
  { text: props.settings.primaryText ?? 'Приём и лечение', url: safeTileUrl(props.settings.primaryUrl ?? booking?.to), className: 'booking-link' },
  { text: props.settings.secondaryText ?? 'Всё о госпитализации', url: safeTileUrl(props.settings.secondaryUrl ?? '/services'), className: 'departments-link' },
].filter(link => link.text && link.url))
</script>

<template>
  <section class="demo-banner" :aria-labelledby="titleId">
    <div class="container banner-layout">
      <div class="banner-copy">
        <div class="banner-accent" aria-hidden="true"></div>
        <component :is="heading" :id="titleId" class="banner-heading">{{ settings.title ?? hospital.name }}</component>
        <p v-if="settings.description !== ''">{{ settings.description ?? 'Начните своё лечение сегодня' }}</p>
        <div v-if="links.length" class="banner-actions">
          <NuxtLink v-for="link in links" :key="link.className" :to="link.url" :external="/^https?:/.test(link.url)" :class="link.className">
            {{ link.text }}
            <UIcon v-if="link.className === 'booking-link'" name="i-tabler-arrow-right" :size="20" mode="svg" aria-hidden="true" />
          </NuxtLink>
        </div>
      </div>

      <div v-if="settings.shape === 'circle' || settings.shape === 'rectangle'" class="banner-art-single" :class="settings.shape">
        <img :src="image" alt="" />
      </div>
      <div v-else class="banner-art" aria-hidden="true" :style="{ '--banner-image': 'url(' + JSON.stringify(image) + ')' }">
        <span class="art-tile art-detail"></span>
        <span class="art-tile art-photo"></span>
        <span class="art-tile art-brand">
          <UIcon name="i-tabler-heartbeat" :size="38" mode="svg" />
        </span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.demo-banner {
  background: #f4f5f7;
  color: #313b48;
  padding-block: clamp(32px, 6vw, 82px);
}
.banner-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(0, 1fr);
  align-items: center;
  gap: clamp(24px, 5vw, 72px);
}
.banner-accent { width: 48px; height: 4px; margin-bottom: 20px; border-radius: 4px; background: #ff6f15; }
.banner-heading {
  max-width: 18ch;
  margin: 0;
  font-weight: 750;
  line-height: 1.08;
  overflow-wrap: anywhere;
}

.banner-heading:is(h1) {
  font-size: clamp(28px, 4vw, 58px);
}

.banner-heading:is(h2) {
  font-size: clamp(26px, 3.5vw, 48px);
}

.banner-heading:is(h3) {
  font-size: clamp(23px, 3vw, 38px);
}

.banner-heading:is(h4) {
  font-size: clamp(21px, 2.5vw, 30px);
}

.banner-heading:is(h5) {
  font-size: clamp(18px, 2vw, 24px);
}

.banner-heading:is(h6) {
  font-size: clamp(16px, 1.5vw, 20px);
}
p { max-width: 42ch; margin: 18px 0 24px; font-size: clamp(16px, 1.5vw, 19px); line-height: 1.55; }
.banner-actions { display: flex; align-items: center; flex-wrap: wrap; gap: 12px 20px; }
.banner-actions a { display: inline-flex; align-items: center; gap: 8px; min-height: 44px; font-weight: 650; }
.booking-link { padding: 10px 16px; border-radius: 999px; background: #ff6f15; color: #171c23; }
.booking-link:hover { background: #ffa66f; }
.departments-link { color: #313b48; text-underline-offset: 4px; text-decoration: underline; }
.banner-art { display: grid; grid-template-columns: 1fr 1.35fr; grid-template-rows: 1fr .48fr; gap: 10px; aspect-ratio: 5 / 4; }
.art-tile { border-radius: 22px; }
.art-detail, .art-photo {
  background-color: #dbe0e8;
  background-image: var(--banner-image);
  background-repeat: no-repeat;
  filter: grayscale(1);
}
.art-photo { grid-area: 1 / 2 / 3 / 3; background-size: auto 100%; background-position: 90% center; }
.art-detail { background-size: auto 170%; background-position: 91% 78%; margin-top: 14%; }
.art-brand { display: grid; place-items: center; color: #ff6f15; background: #313b48; }
.banner-art-single img { width: 100%; aspect-ratio: 5 / 4; object-fit: cover; border-radius: 22px; }
.banner-art-single.circle img { border-radius: 50%; aspect-ratio: 1; }
@media (max-width: 720px) {
  .banner-layout { grid-template-columns: minmax(0, 1fr); }
  .banner-art { width: min(100%, 440px); }
}
</style>
