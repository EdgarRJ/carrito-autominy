"""Ajusta el freno de emergencia propio del carro (/autonomics/emergency_stop) al espacio libre que se pide delante y
detrás de las defensas, y lo vuelve a poner si ese nodo se reinicia (sus cambios se pierden al reiniciar el carro).

Cómo frena el nodo de fábrica (carrito_casa/carro_NUC/autominy_ws_src/emergency_stop/src/EmergencyStop.cpp), con r la
distancia medida desde el LiDAR:
  adelante:  forward_minimum_distance < r <= brake_distance + forward_minimum_distance, en ±angle_front/2
  atrás:     reverse_minimum_distance < r <= brake_distance + reverse_minimum_distance, en ±angle_back/2
brake_distance es el mismo para los dos lados; el inicio de cada zona sí es independiente. La defensa delantera está a
0.19 m del LiDAR y la trasera a 0.22 m. Con los valores de fábrica (0.45, 0.07, 0.28) frenaba a ~33 cm de la defensa
delantera y a ~51 cm de la trasera.

Con 25 cm por lado: atrás 0.22 + 0.25 = 0.47 = brake + 0.28  ->  brake_distance 0.19
                    adelante 0.19 + 0.25 = 0.44 = 0.19 + fmin ->  forward_minimum_distance 0.25
Así el freno de fábrica no mira los primeros 6 cm frente a la defensa delantera (r <= 0.25); esa franja la cubre la
caja del seguidor (follower_node.blocked), que empieza 5 cm detrás de la defensa.
"""
import rclpy
from rcl_interfaces.msg import Parameter, ParameterType, ParameterValue
from rcl_interfaces.srv import GetParameters, SetParameters
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node


class FrenoFabrica(Node):
    def __init__(self):
        super().__init__("freno_fabrica")
        p = self.declare_parameter
        destino = p("emergency_stop_node", "/autonomics/emergency_stop").value
        libre_frente = p("clear_front", 0.25).value
        libre_atras = p("clear_back", 0.25).value
        defensa_frente = p("front_bumper_from_lidar", 0.19).value
        defensa_atras = p("rear_bumper_from_lidar", 0.22).value
        rmin = p("reverse_minimum_distance", 0.28).value     # más cerca, el LiDAR ve al propio carro
        brake = max(0.0, defensa_atras + libre_atras - rmin)
        fmin = max(0.0, defensa_frente + libre_frente - brake)
        self.valores = {"brake_distance": round(brake, 3), "forward_minimum_distance": round(fmin, 3),
                        "reverse_minimum_distance": round(rmin, 3)}
        self.resumen = "adelante %.0f cm, atrás %.0f cm de las defensas (brake_distance %.2f, forward_minimum %.2f, " \
                       "reverse_minimum %.2f)" % (100 * (brake + fmin - defensa_frente), 100 * (brake + rmin - defensa_atras),
                                                  brake, fmin, rmin)
        self.get_cli = self.create_client(GetParameters, destino + "/get_parameters")
        self.set_cli = self.create_client(SetParameters, destino + "/set_parameters")
        self.destino, self.ocupado, self.avisado, self.puesto = destino, False, False, False
        self.create_timer(p("check_period_s", 5.0).value, self.revisar)
        self.revisar()

    def revisar(self):
        if self.ocupado:
            return
        if not self.get_cli.service_is_ready() or not self.set_cli.service_is_ready():
            if not self.avisado:
                self.get_logger().warn("Espero al freno de fábrica (%s)..." % self.destino)
                self.avisado = True
            self.puesto = False
            return
        self.ocupado = True
        f = self.get_cli.call_async(GetParameters.Request(names=list(self.valores)))
        f.add_done_callback(self.comparar)

    def comparar(self, f):
        try:
            actuales = [v.double_value for v in f.result().values]
        except Exception as e:      # noqa: BLE001 - el nodo de fábrica se cayó a medio camino
            self.get_logger().warn("No pude leer el freno de fábrica: %s" % e)
            self.ocupado = False
            return
        if len(actuales) == len(self.valores) and all(abs(a - b) < 1e-3 for a, b in zip(actuales, self.valores.values())):
            if not self.puesto:
                self.get_logger().info("Freno de fábrica ya estaba en: " + self.resumen)
                self.puesto = True
            self.ocupado = False
            return
        req = SetParameters.Request(parameters=[
            Parameter(name=k, value=ParameterValue(type=ParameterType.PARAMETER_DOUBLE, double_value=float(v)))
            for k, v in self.valores.items()])
        if self.puesto:
            self.get_logger().warn("El freno de fábrica volvió a sus valores (¿se reinició?): lo ajusto otra vez")
        self.set_cli.call_async(req).add_done_callback(self.puesto_ok)

    def puesto_ok(self, f):
        try:
            ok = all(r.successful for r in f.result().results)
        except Exception:           # noqa: BLE001
            ok = False
        if ok:
            self.get_logger().info("Freno de fábrica ajustado: " + self.resumen)
            self.puesto = True
        else:
            self.get_logger().error("El freno de fábrica rechazó el ajuste; sigue con sus valores")
        self.ocupado = False


def main():
    rclpy.init()
    n = FrenoFabrica()
    try:
        rclpy.spin(n)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        n.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
