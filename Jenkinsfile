// Corre un comando dentro de la imagen de la app y rescata su reporte
def enContenedor(String nombre, String comando, String reporte) {
    sh """
        docker rm -f ${nombre} >/dev/null 2>&1 || true
        rc=0
        docker run --name ${nombre} ${env.IMAGEN} sh -c '${comando}' || rc=\$?
        docker cp ${nombre}:/tmp/${reporte} reportes/${reporte} || true
        docker rm -f ${nombre} >/dev/null
        exit \$rc
    """
}

pipeline {
    agent any
    options { disableConcurrentBuilds() }
    environment {
        IMAGEN = "ev3-app:${BUILD_NUMBER}"
        RED    = 'ev3'
    }
    stages {
        stage('Build') {
            steps {
                sh '''
                    rm -rf reportes && mkdir reportes
                    git log -1 --format="build=$BUILD_NUMBER commit=%H autor=%an fecha=%ad mensaje=%s" | tee reportes/trazabilidad.txt
                    docker build -t $IMAGEN .
                    docker run --rm $IMAGEN pip freeze > reportes/dependencias_instaladas.txt
                '''
            }
        }
        stage('Test') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    enContenedor('ev3-test',
                        'pip install -q pytest && python -m pytest -v --junitxml=/tmp/tests.xml',
                        'tests.xml')
                }
            }
        }
        stage('Analisis de codigo (Bandit)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    enContenedor('ev3-bandit',
                        'pip install -q bandit && python -m bandit app.py -f txt -o /tmp/bandit.txt',
                        'bandit.txt')
                }
            }
        }
        stage('Dependencias (pip-audit)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    enContenedor('ev3-audit',
                        'pip install -q pip-audit && python -m pip_audit -r requirements.txt -f markdown -o /tmp/pip-audit.md',
                        'pip-audit.md')
                }
            }
        }
        stage('Deploy a pruebas') {
            steps {
                sh '''
                    docker network inspect $RED >/dev/null 2>&1 || docker network create $RED
                    docker rm -f ev3-staging >/dev/null 2>&1 || true
                    docker run -d --name ev3-staging --network $RED $IMAGEN
                    for i in $(seq 1 20); do
                        docker exec ev3-staging python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:5000/')" 2>/dev/null && exit 0
                        sleep 2
                    done
                    docker logs ev3-staging
                    exit 1
                '''
            }
        }
        stage('Seguridad (OWASP ZAP)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    // Se entrega la URL con el parametro "input" para que ZAP lo ataque
                    sh '''
                        docker rm -f ev3-zap >/dev/null 2>&1 || true
                        rc=0
                        docker run --name ev3-zap --network $RED -u root -v /zap/wrk \
                            ghcr.io/zaproxy/zaproxy:stable zap-full-scan.py \
                            -t "http://ev3-staging:5000/?input=hola" -m 2 -I \
                            -r zap.html -J zap.json \
                            || rc=$?
                        docker cp ev3-zap:/zap/wrk/zap.html reportes/zap.html
                        docker cp ev3-zap:/zap/wrk/zap.json reportes/zap.json
                        docker rm -f -v ev3-zap >/dev/null
                        [ $rc -eq 0 ] || exit $rc
                        if grep -Eq '"riskcode": *"3"' reportes/zap.json; then
                            echo "ZAP encontro alertas de riesgo ALTO"
                            exit 1
                        fi
                    '''
                }
            }
        }
        stage('Deploy a produccion') {
            // Solo se publica si ninguna revision anterior encontro problemas
            when { expression { currentBuild.currentResult == 'SUCCESS' } }
            steps {
                sh '''
                    docker rm -f ev3-app >/dev/null 2>&1 || true
                    docker run -d --name ev3-app --network $RED --restart unless-stopped \
                        -p 127.0.0.1:5000:5000 -e METRICS_PORT=8000 $IMAGEN
                    echo "produccion=$IMAGEN" >> reportes/trazabilidad.txt
                '''
            }
        }
    }
    post {
        always {
            junit allowEmptyResults: true, testResults: 'reportes/tests.xml'
            archiveArtifacts artifacts: 'reportes/**', allowEmptyArchive: true, fingerprint: true
            sh 'docker rm -f ev3-staging >/dev/null 2>&1 || true'
        }
    }
}
