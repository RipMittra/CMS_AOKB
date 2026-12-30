<script setup>
defineProps({ code: String, title: String, price: String })
const booking = inject('paidServiceBooking', null)
const contact = computed(() => booking?.contact.value)
const row = Symbol()
const open = computed(() => booking?.selected.value === row)
function toggle() {
  if (contact.value) booking.selected.value = open.value ? null : row
}
</script>

<template>
  <tr :class="{ clickable: contact, active: open }" @click="toggle">
    <td>{{ code }}</td>
    <td>
      <button v-if="contact" type="button" :aria-expanded="open" :aria-label="title + ' — уточнить порядок записи'" @click.stop="toggle">
        {{ title }}
      </button>
      <template v-else>{{ title }}</template>
    </td>
    <td>{{ price }}</td>
  </tr>
  <tr v-if="contact && open" class="booking">
    <td colspan="3">
      <div class="booking-content">
        <div>
          <strong>Как записаться</strong>
          <p>Позвоните в отделение платных услуг. Назовите услугу и уточните, нужна ли предварительная запись.</p>
        </div>
        <a :href="contact.href">
          {{ contact.phone }}
          <span><UIcon name="i-tabler-phone-call" mode="svg" aria-hidden="true" />Позвонить</span>
        </a>
      </div>
    </td>
  </tr>
</template>

<style scoped>
td{padding:12px 16px;vertical-align:top;overflow-wrap:anywhere;border-top:1px solid var(--brand-gray)}
td:first-child{width:20%;font-size:14px}
td:last-child{text-align:right;font-weight:600;white-space:nowrap;font-variant-numeric:tabular-nums}
.clickable{cursor:pointer}
.clickable:hover td{background:var(--brand-gray-light)}
.clickable button{display:flex;align-items:center;justify-content:space-between;gap:12px;width:100%;padding:0;border:0;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer}
button::after{content:'';flex:none;width:7px;height:7px;border:solid var(--brand-orange-dark);border-width:0 2px 2px 0;transform:rotate(45deg)}
.active button::after{transform:rotate(225deg)}
.active td,.booking td{background:var(--brand-gray-light)}
.active button{font-weight:600}
.active td:first-child,.booking td{box-shadow:inset 3px 0 var(--brand-orange)}
.booking td{width:auto;text-align:left;font-weight:400;white-space:normal;color:var(--brand-graphite);border:0;padding-top:0}
.booking-content,.booking a{display:flex;flex-wrap:wrap;align-items:center;gap:10px 18px}
.booking-content{border-top:1px solid var(--brand-gray);padding-top:12px;justify-content:space-between}
.booking-content>div{flex:1 1 26rem}
.booking p{margin:3px 0 0;line-height:1.5}
.booking a{color:inherit;font-weight:700;text-decoration:none;font-size:16px}
.booking a span{display:inline-flex;align-items:center;gap:8px;padding:10px 16px;background:var(--brand-orange);color:var(--brand-graphite-dark);border-radius:8px;font-size:15px}
.booking a:hover span{background:#ff873d}
:is(button,a):focus-visible{outline:2px solid var(--brand-orange-dark);outline-offset:3px}
@container(max-width:600px){
  tr{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px;padding:12px;border-top:1px solid var(--brand-gray)}
  td,td:first-child{width:auto;border:0;padding:0}
  td:nth-child(2){grid-column:1/-1;grid-row:1}
  td:first-child{color:var(--text-muted)}
  .booking,.active{background:var(--brand-gray-light);box-shadow:inset 3px 0 var(--brand-orange)}
  .booking{padding-top:0;border:0}
  .active td:first-child,.booking td{box-shadow:none}
  .booking td{grid-column:1/-1}
}
</style>
