#include <Arduino.h>
#include <ESP32Servo.h>

const int pinOjoIzq = 13, pinOjoDer = 12, pinCejaIzq = 14, pinCejaDer = 27;

Servo ojoIzq, ojoDer, cejaIzq, cejaDer;

void setup() {
  ojoIzq.attach(pinOjoIzq, 500, 2400);
  ojoDer.attach(pinOjoDer, 500, 2400);
  cejaIzq.attach(pinCejaIzq, 500, 2400);
  cejaDer.attach(pinCejaDer, 500, 2400);
  Serial.begin(115200);
  Serial.println("Ready to read: ");
}

void loop() {
   if (Serial.available()) {
    String emocion = Serial.readStringUntil('\n');
    emocion.trim(); // eliminar espacios y saltos de línea

    if (emocion == "enojado") {
      enojado();
    } else if (emocion == "neutral") {
      neutral();
    } else if (emocion == "sorprendido") {
      sorprendido();
    } else {
      Serial.println("Emoción desconocida: " + emocion);
    }
  }
}

void sorprendido(){
  ojoIzq.write(0);
  ojoDer.write(170);
  cejaIzq.write(120);
  cejaDer.write(40);
}

void neutral(){
  ojoIzq.write(45);
  ojoDer.write(135);
  cejaIzq.write(90);
  cejaDer.write(90);
}

void enojado(){
  ojoIzq.write(60);
  ojoDer.write(100);
  cejaIzq.write(40);
  cejaDer.write(120);
}


