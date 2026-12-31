// CE1112 · Proyecto 3. Arduino-ESP32 3.x para ESP32 clásico con DAC en GPIO25.
#include <Arduino.h>
#include "driver/dac_oneshot.h"
#include "driver/gptimer.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_adc/adc_cali_scheme.h"
#include "filtros.h"

#if !CONFIG_IDF_TARGET_ESP32
#error Seleccionar ESP32 Dev Module para el ESP32 clasico.
#endif

constexpr int N = 128;
struct Control { uint8_t modo, familia; };
struct Muestra { uint16_t pin; int16_t salida; };
struct __attribute__((packed)) Bloque {
  char firma[4];
  uint32_t numero, us, perdidas;
  Control seleccion;
  uint16_t alarmas;
  Muestra datos[N];
  uint16_t suma;
};
static_assert(sizeof(Bloque) == 534, "Formato del visor");

static adc_oneshot_unit_handle_t adc;
static adc_cali_handle_t calibracion;
static dac_oneshot_handle_t dac;
static gptimer_handle_t reloj;
static QueueHandle_t bloques, cambios;
static TaskHandle_t tarea;
static p3::Filtros filtros;

static bool IRAM_ATTR tic(gptimer_handle_t, const gptimer_alarm_event_data_t*, void*) {
  BaseType_t despertar = pdFALSE;
  vTaskNotifyGiveFromISR(tarea, &despertar);
  return despertar == pdTRUE;
}

static void adquirir(void*) {
  uint32_t numero = 0, perdidas = 0, anterior = 0;
  Control modo{0, 75};
  Bloque b{};
  memcpy(b.firma, "CE3!", 4);
  for (;;) {
    xQueueReceive(cambios, &modo, 0);
    b.seleccion = modo;
    b.numero = numero++;
    b.alarmas = 0;
    for (int i = 0; i < N; ++i) {
      const uint32_t tics = ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
      const uint32_t ahora = micros();
      if (tics > 1) perdidas += tics - 1;
      if (anterior && (ahora - anterior > 100 || ahora - anterior < 33)) b.alarmas |= 8;
      anterior = ahora;
      if (i == 0) b.us = ahora;

      int raw, mv;
      if (adc_oneshot_read(adc, ADC_CHANNEL_6, &raw) != ESP_OK ||
          adc_cali_raw_to_voltage(calibracion, raw, &mv) != ESP_OK) {
        mv = (p3::ADC_1V + p3::ADC_4V) / 2;
        b.alarmas |= 1;
      }
      if (mv < 150 || mv > 2450) b.alarmas |= 1;
      const p3::Salidas y = filtros.paso(mv, modo.familia == 50);
      if (y.alarma) b.alarmas |= 2;
      bool recorte;
      const uint8_t codigo = y.dac(modo.modo, recorte);
      if (dac_oneshot_output_voltage(dac, codigo) != ESP_OK || recorte) b.alarmas |= 4;
      b.datos[i] = {uint16_t(mv), int16_t(y.elegir(modo.modo))};
    }
    b.perdidas = perdidas;
    // Si se llena la cola, se pierde una trama del visor, nunca se espera al USB.
    xQueueSend(bloques, &b, 0);
  }
}

void setup() {
  Serial.begin(921600);
  adc_oneshot_unit_init_cfg_t unidad{};
  unidad.unit_id = ADC_UNIT_1;
  ESP_ERROR_CHECK(adc_oneshot_new_unit(&unidad, &adc));
  adc_oneshot_chan_cfg_t canal{};
  canal.atten = ADC_ATTEN_DB_12;
  canal.bitwidth = ADC_BITWIDTH_12;
  ESP_ERROR_CHECK(adc_oneshot_config_channel(adc, ADC_CHANNEL_6, &canal)); // GPIO34
  adc_cali_line_fitting_config_t cal{};
  cal.unit_id = ADC_UNIT_1;
  cal.atten = canal.atten;
  cal.bitwidth = canal.bitwidth;
  cal.default_vref = 1100;  // respaldo para chips sin Vref en eFuse
  ESP_ERROR_CHECK(adc_cali_create_scheme_line_fitting(&cal, &calibracion));

  dac_oneshot_config_t salida{};
  salida.chan_id = DAC_CHAN_0;  // GPIO25
  ESP_ERROR_CHECK(dac_oneshot_new_channel(&salida, &dac));
  ESP_ERROR_CHECK(dac_oneshot_output_voltage(dac, 128));

  bloques = xQueueCreate(6, sizeof(Bloque));
  cambios = xQueueCreate(1, sizeof(Control));
  if (!bloques || !cambios ||
      xTaskCreatePinnedToCore(adquirir, "ADC-DSP-DAC", 6144, nullptr, 18, &tarea, 1) != pdPASS)
    abort();
  gptimer_config_t cfg{};
  cfg.clk_src = GPTIMER_CLK_SRC_DEFAULT;
  cfg.direction = GPTIMER_COUNT_UP;
  cfg.resolution_hz = p3::RELOJ;
  ESP_ERROR_CHECK(gptimer_new_timer(&cfg, &reloj));
  gptimer_event_callbacks_t cb{};
  cb.on_alarm = tic;
  ESP_ERROR_CHECK(gptimer_register_event_callbacks(reloj, &cb, nullptr));
  gptimer_alarm_config_t alarma{};
  alarma.alarm_count = p3::PERIODO;
  alarma.flags.auto_reload_on_alarm = true;
  ESP_ERROR_CHECK(gptimer_set_alarm_action(reloj, &alarma));
  ESP_ERROR_CHECK(gptimer_enable(reloj));
  ESP_ERROR_CHECK(gptimer_start(reloj));
}

void loop() {
  static Control c{0, 75};
  while (Serial.available()) {
    const int tecla = Serial.read();
    if (tecla >= '0' && tecla <= '2') c.modo = tecla - '0';
    else if (tecla == '5' || tecla == '7') c.familia = tecla == '5' ? 50 : 75;
    else continue;
    xQueueOverwrite(cambios, &c);
  }
  Bloque b;
  if (xQueueReceive(bloques, &b, pdMS_TO_TICKS(20)) == pdTRUE) {
    const uint8_t* bytes = reinterpret_cast<const uint8_t*>(&b);
    b.suma = 0;
    for (size_t i = 0; i < sizeof(b)-2; ++i) b.suma += bytes[i];
    Serial.write(bytes, sizeof(b));
  }
}
