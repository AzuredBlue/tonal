import QtQuick
import org.kde.kirigami as Kirigami

// The colors, such as @surface@, are filled in by kde-expressive.
Rectangle {
    id: root

    property int stage

    color: "@surface@"
    onStageChanged: {
        if (stage == 2)
            content.opacity = 1;
        else if (stage == 5)
            content.opacity = 0;
    }

    Rectangle {
        id: content

        anchors.centerIn: parent
        width: Kirigami.Units.gridUnit * 8
        height: width
        radius: width / 2
        color: "@surface_container_high@"
        opacity: 0
        Behavior on opacity {
            OpacityAnimator {
                duration: Kirigami.Units.veryLongDuration
                easing.type: Easing.InOutQuad
            }
        }

        Image {
            anchors.centerIn: parent
            width: Math.round(parent.width * 0.6)
            height: width
            sourceSize: Qt.size(width, height)
            source: "cookie.svg"
            RotationAnimator on rotation {
                from: 0
                to: 360
                duration: 6000
                loops: Animation.Infinite
                running: Kirigami.Units.longDuration > 1 // off when animations are disabled
            }
        }
    }
}
