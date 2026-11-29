import 'dart:convert';
import 'package:flutter/services.dart';
import 'package:mqtt_client/mqtt_client.dart';
import 'package:mqtt_client/mqtt_server_client.dart';

class MqttAlertaService {
  static const String _servidor    = '192.168.1.100';
  static const int    _puerto      = 1883;
  static const String _clientId    = 'alasena_app_01';
  static const String _topicoBase  = 'alasena/alertas/#';

  late MqttServerClient _client;
  final Function(AlertaMesa) onAlertaRecibida;

  MqttAlertaService({required this.onAlertaRecibida});

  Future<void> conectar() async {
    _client = MqttServerClient(_servidor, _clientId);
    _client.port           = _puerto;
    _client.keepAlivePeriod = 20;
    _client.logging(on: false);
    _client.onConnected    = _onConectado;
    _client.onDisconnected = _onDesconectado;

    final connMsg = MqttConnectMessage()
        .withClientIdentifier(_clientId)
        .startClean()
        .withWillQos(MqttQos.atLeastOnce);
    _client.connectionMessage = connMsg;

    try {
      await _client.connect();
    } catch (e) {
      print('Error de conexión MQTT: $e');
      _client.disconnect();
    }
  }

  void _onConectado() {
    print('Conectado al bróker MQTT');
    _client.subscribe(_topicoBase, MqttQos.atLeastOnce);
    _client.updates!.listen(_procesarMensaje);
  }

  void _onDesconectado() {
    print('Desconectado del bróker MQTT — reintentando...');
    Future.delayed(const Duration(seconds: 3), conectar);
  }

  Future<void> _procesarMensaje(
      List<MqttReceivedMessage<MqttMessage?>> mensajes) async {
    for (final mensaje in mensajes) {
      final MqttPublishMessage pubMsg =
          mensaje.payload as MqttPublishMessage;
      final payload = MqttPublishPayload.bytesToStringAsString(
          pubMsg.payload.message);
      final data = jsonDecode(payload) as Map<String, dynamic>;

      final alerta = AlertaMesa(
        mesa:       data['mesa']      as String,
        tipo:       data['tipo']      as String,
        timestamp:  data['timestamp'] as int,
      );

      // Activar vibración según tipo de solicitud
      await _vibrar(alerta.tipo);

      // Notificar a la UI
      onAlertaRecibida(alerta);
    }
  }

  Future<void> _vibrar(String tipo) async {
    // Patrones distintos según el tipo de solicitud
    switch (tipo) {
      case 'pedido':
        // Patrón: vibrar 200ms — pausa 100ms — vibrar 200ms
        await HapticFeedback.mediumImpact();
        await Future.delayed(const Duration(milliseconds: 100));
        await HapticFeedback.mediumImpact();
        break;
      case 'cuenta':
        // Patrón: vibrar 500ms continuo
        await HapticFeedback.heavyImpact();
        break;
      case 'asistencia':
        // Patrón: tres vibraciones cortas rápidas
        for (int i = 0; i < 3; i++) {
          await HapticFeedback.lightImpact();
          await Future.delayed(const Duration(milliseconds: 80));
        }
        break;
    }
  }
}

class AlertaMesa {
  final String mesa;
  final String tipo;
  final int    timestamp;
  const AlertaMesa({
    required this.mesa,
    required this.tipo,
    required this.timestamp,
  });
}
